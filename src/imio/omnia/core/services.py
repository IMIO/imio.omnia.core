from imio.helpers.security import fplog
from imio.omnia.core import oauth
from imio.omnia.core.interfaces import IOmniaCoreAPIService
from imio.omnia.core.interfaces import IOmniaOpenAIService
from imio.omnia.core.interfaces import IOrganizationIDProvider
from imio.omnia.core.settings import get_api_timeout
from imio.omnia.core.settings import get_application_id
from imio.omnia.core.settings import get_openai_api_key
from imio.omnia.core.settings import get_openai_extra_headers
from imio.omnia.core.settings import get_setting
from urllib.parse import urlparse
from zope.component import adapter
from zope.component import getAdapter
from zope.interface import implementer
from zope.interface import Interface
from zope.publisher.interfaces.browser import IBrowserRequest

import httpx2
import json
import logging
import os
import time

logger = logging.getLogger(__name__)

# Timeout in seconds of an OCR call. The Omnia Core API stops an OCR call after 300 seconds.
# The margin lets the client receive that answer.
OCR_TIMEOUT = 330


def _upload_size(files):
    """Return the total size in bytes of the uploads in ``files``.

    ``files`` has the format of the httpx2 ``files`` argument.
    An upload with an unknown size counts as zero.
    """
    if not files:
        return 0
    values = (
        files.values() if isinstance(files, dict) else [value for _name, value in files]
    )
    total = 0
    for value in values:
        content = value[1] if isinstance(value, tuple) else value
        if isinstance(content, (bytes, str)):
            total += len(content)
            continue
        try:
            position = content.tell()
            total += content.seek(0, os.SEEK_END)
            content.seek(position)
        except (AttributeError, OSError, ValueError):
            pass
    return total


class BaseOmniaService:
    """Shared HTTP logic for Omnia service adapters."""

    registry_url_field = None  # override in subclasses
    auth_type_field = "core_auth_type"  # override in subclasses
    default_auth_type = "oauth2"  # override in subclasses

    def __init__(self, context, request):
        self.context = context
        self.request = request
        self.api_timeout = get_api_timeout()

    @property
    def base_url(self):
        return get_setting(self.registry_url_field, default="")

    def _headers(self):
        application_id = get_application_id()
        organization_id = getAdapter(self.context, IOrganizationIDProvider)()
        headers = {}
        if application_id:
            headers["x-imio-application"] = application_id
        if organization_id:
            headers["x-imio-municipality"] = organization_id
        return headers

    def _auth_type(self):
        return get_setting(self.auth_type_field, default=self.default_auth_type)

    def _use_oauth(self):
        return self._auth_type() == "oauth2"

    def _log_request(self, path, duration_ms, exc=None, extra=""):
        segment = (
            path.rstrip("/").rsplit("/", 1)[-1] or path
        )  # We'll keep just the action to keep the log shorter
        action = f"omnia.{segment}"
        details = f"duration_ms={duration_ms}"
        if extra:
            details += f" {extra}"
        fplog(action, details)
        if isinstance(exc, httpx2.HTTPStatusError):
            logger.warning("Omnia API HTTP error: %s %s", action, details)
        elif exc is not None:
            logger.error(
                "Omnia API unexpected error: %s %s", action, details, exc_info=exc
            )

    def send(self, method, path, timeout=None, **kwargs):
        url = f"{self.base_url}{path}"
        headers = {**self._headers(), **kwargs.pop("headers", {})}
        if timeout is None:
            timeout = self.api_timeout
        payload = kwargs.get("json") or kwargs.get("data")
        # The audit log gets sizes only. It does not get the payload or the file names.
        input_len = (len(str(payload)) if payload else 0) + _upload_size(
            kwargs.get("files")
        )
        start = time.monotonic()
        error_extra = ""
        current_exc = None
        try:
            if self._use_oauth():
                client = oauth.get_oauth_client()
                response = client.request(
                    method, url, headers=headers, timeout=self.api_timeout, **kwargs
                )
            else:
                response = httpx2.request(
                    method, url, headers=headers, timeout=self.api_timeout, **kwargs
                )
            response.raise_for_status()
            return response.json()
        except httpx2.HTTPStatusError as exc:
            error_extra = f" error=http_{exc.response.status_code}"
            current_exc = exc
            raise
        except Exception as exc:
            error_extra = f" error={type(exc).__name__}"
            current_exc = exc
            raise
        finally:
            duration_ms = round((time.monotonic() - start) * 1000)
            self._log_request(
                path,
                duration_ms,
                exc=current_exc,
                extra=f"input_len={input_len}{error_extra}",
            )

    def post_json(self, path, payload):
        return self.send("POST", path, json=payload)


@adapter(Interface, IBrowserRequest)
@implementer(IOmniaCoreAPIService)
class OmniaCoreAPIService(BaseOmniaService):
    registry_url_field = "core_api_url"

    def expand_text(self, input, expansion_target=50):
        return self.post_json(
            "/v1/agents/expand-text",
            {"input": input, "expansion_target": expansion_target},
        )

    def improve_text(self, input):
        return self.post_json("/v1/agents/improve-text", {"input": input})

    def reduce_text(self, input, reduction_target=30):
        return self.post_json(
            "/v1/agents/reduce-text",
            {"input": input, "reduction_target": reduction_target},
        )

    def suggest_titles(self, input):
        return self.post_json("/v1/agents/suggest-titles", {"input": input})

    def convert_meeting_notes_to_minutes(self, meeting_name, meeting_notes):
        return self.post_json(
            "/v1/agents/convert-meeting-notes-to-minutes",
            {"meeting_name": meeting_name, "meeting_notes": meeting_notes},
        )

    def categorize_content(self, input, vocabulary, unique=False):
        return self.post_json(
            "/v1/agents/categorize-content",
            {"input": input, "vocabulary": vocabulary, "unique": unique},
        )

    def correct_text(self, input):
        return self.post_json("/v1/agents/correct-text", {"input": input})

    def make_accessible(self, input):
        return self.post_json("/v1/agents/make-accessible", {"input": input})

    def translate_text(self, input, target_language):
        return self.post_json(
            "/v1/agents/translate-text",
            {"input": input, "target_language": target_language},
        )

    def deduce_metadata(self, input=None, image_url=None, image_file=None):
        data = {}
        files = {}
        if input is not None:
            data["input"] = input
        if image_url is not None:
            data["image_url"] = image_url
        if image_file is not None:
            files["image_file"] = image_file
        return self.send(
            "POST",
            "/v1/agents/deduce-metadata",
            data=data,
            files=files or None,
        )

    def _ocr(
        self,
        path,
        data,
        file=None,
        document_url=None,
        pages=None,
        extract_header_footer=False,
        table_format=None,
        image_descriptions=False,
        confidence=False,
        timeout=None,
    ):
        """Send an OCR request and return the parsed JSON.

        ``data`` holds the form fields that are specific to the endpoint.
        An option that keeps its default value is not sent.
        """
        if (file is None) == (document_url is None):
            raise ValueError("Give exactly one of file and document_url")
        if document_url is not None:
            data["document_url"] = document_url
        if pages is not None:
            data["pages"] = pages
        if extract_header_footer:
            data["extract_header_footer"] = "true"
        if table_format is not None:
            data["table_format"] = table_format
        if image_descriptions:
            data["image_descriptions"] = "true"
        if confidence:
            data["confidence"] = "true"
        return self.send(
            "POST",
            path,
            timeout=OCR_TIMEOUT if timeout is None else timeout,
            data=data,
            files={"file": file} if file is not None else None,
        )

    def ocr_markdown(
        self,
        file=None,
        document_url=None,
        pages=None,
        extract_header_footer=False,
        table_format=None,
        image_descriptions=False,
        confidence=False,
        timeout=None,
    ):
        return self._ocr(
            "/v1/ocr/markdown",
            {},
            file=file,
            document_url=document_url,
            pages=pages,
            extract_header_footer=extract_header_footer,
            table_format=table_format,
            image_descriptions=image_descriptions,
            confidence=confidence,
            timeout=timeout,
        )

    def ocr_extractions(
        self,
        output_schema,
        file=None,
        document_url=None,
        strict=True,
        instructions=None,
        pages=None,
        extract_header_footer=False,
        table_format=None,
        image_descriptions=False,
        confidence=False,
        timeout=None,
    ):
        if not isinstance(output_schema, str):
            output_schema = json.dumps(output_schema)
        data = {"output_schema": output_schema}
        if not strict:
            data["strict"] = "false"
        if instructions is not None:
            data["instructions"] = instructions
        return self._ocr(
            "/v1/ocr/extractions",
            data,
            file=file,
            document_url=document_url,
            pages=pages,
            extract_header_footer=extract_header_footer,
            table_format=table_format,
            image_descriptions=image_descriptions,
            confidence=confidence,
            timeout=timeout,
        )


@adapter(Interface, IBrowserRequest)
@implementer(IOmniaOpenAIService)
class OmniaOpenAIService(BaseOmniaService):
    registry_url_field = "openai_api_url"
    auth_type_field = "openai_auth_type"
    default_auth_type = "oauth2"

    def _use_oauth(self):
        """Return whether this request should use the shared OAuth2 client.

        This host check is a *leak guard*, not routing logic: if the admin
        configured openai_auth_type=oauth2 against a non-iMio-hosted gateway
        (e.g. api.openai.com), refuse rather than silently sending the iMio
        Keycloak SSO-Apps JWT to a third party.
        """
        if not super()._use_oauth():
            return False
        if "imio.be" not in urlparse(self.base_url).netloc:
            raise ValueError(
                "openai_auth_type=oauth2 but openai_api_url host is not iMio-hosted; "
                "refusing to send the SSO-Apps token to a third party"
            )
        return True

    def _headers(self):
        # Only send iMio-specific headers (x-imio-application, x-imio-municipality)
        # to iMio-hosted endpoints; external providers (e.g. openai.com) reject them.
        if "imio.be" in urlparse(self.base_url).netloc:
            headers = super()._headers()
        else:
            headers = {}
        if self._auth_type() == "api_key":
            api_key = get_openai_api_key()
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
        extra = get_openai_extra_headers()
        if extra:
            headers.update(extra)
        return headers

    def list_models(self):
        return self.send("GET", "/models")

    def chat_completions(
        self,
        model,
        messages,
        stream=False,
        temperature=None,
        max_tokens=None,
        tools=None,
        tool_choice=None,
    ):
        payload = {"model": model, "messages": messages, "stream": stream}
        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if tools is not None:
            payload["tools"] = tools
        if tool_choice is not None:
            payload["tool_choice"] = tool_choice

        if not stream:
            return self.post_json("/chat/completions", payload)

        return self._stream_completions("/chat/completions", payload)

    def _stream_completions(self, path, payload):
        url = f"{self.base_url}{path}"
        headers = {**self._headers(), "Content-Type": "application/json"}
        input_len = len(str(payload))
        start = time.monotonic()
        error_extra = ""
        current_exc = None
        try:
            if self._use_oauth():
                stream_cm = oauth.get_oauth_client().stream(
                    "POST", url, headers=headers, json=payload, timeout=self.api_timeout
                )
            else:
                stream_cm = httpx2.stream(
                    "POST", url, headers=headers, json=payload, timeout=self.api_timeout
                )
            with stream_cm as response:
                response.raise_for_status()
                yield from self._iter_sse(response)
        except httpx2.HTTPStatusError as exc:
            error_extra = f" error=http_{exc.response.status_code}"
            current_exc = exc
            raise
        except Exception as exc:
            error_extra = f" error={type(exc).__name__}"
            current_exc = exc
            raise
        finally:
            duration_ms = round((time.monotonic() - start) * 1000)
            self._log_request(
                path,
                duration_ms,
                exc=current_exc,
                extra=f"input_len={input_len} streaming=true{error_extra}",
            )

    @staticmethod
    def _iter_sse(response):
        """Yield parsed SSE data chunks from a streaming response."""
        for line in response.iter_lines():
            if not line or not line.startswith("data: "):
                continue
            data = line[len("data: ") :]
            if data == "[DONE]":
                return
            yield json.loads(data)
