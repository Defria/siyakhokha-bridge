"""Authenticated HTTP view for cached bill PDFs."""

from __future__ import annotations

import logging

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .api import SiyakhokhaApiError
from .const import DOCUMENT_URL, DOMAIN
from .coordinator import DocumentNotFound, SiyakhokhaCoordinator

_LOGGER = logging.getLogger(__name__)


class SiyakhokhaDocumentView(HomeAssistantView):
    url = DOCUMENT_URL
    name = "api:siyakhokha_bridge:document"
    requires_auth = True

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass

    async def get(
        self, request: web.Request, entry_id: str, document_id: str
    ) -> web.StreamResponse:
        coordinator = self._hass.data.get(DOMAIN, {}).get(entry_id)
        if not isinstance(coordinator, SiyakhokhaCoordinator):
            raise web.HTTPNotFound()

        try:
            path, download_name = await coordinator.async_get_document(document_id)
        except DocumentNotFound as exc:
            raise web.HTTPNotFound() from exc
        except (SiyakhokhaApiError, OSError, ValueError) as exc:
            _LOGGER.warning("Could not fetch bill %s: %s", document_id, exc)
            raise web.HTTPBadGateway() from exc

        response = web.FileResponse(path)
        response.content_type = "application/pdf"
        response.headers["Content-Disposition"] = f'inline; filename="{download_name}"'
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response
