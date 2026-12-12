import json
from collections.abc import Awaitable, Callable
from decimal import Decimal, InvalidOperation

from fastapi import Request
from fastapi.routing import APIRoute
from starlette.responses import Response


def reject_constant(value: str) -> None:
    raise ValueError("Nonfinite JSON number")


class ExactJSONRequest(Request):
    async def json(self) -> object:
        try:
            return json.loads(
                await self.body(), parse_float=Decimal, parse_constant=reject_constant
            )
        except ValueError, InvalidOperation:
            raise json.JSONDecodeError("Invalid JSON.", "", 0) from None


class ExactJSONRoute(APIRoute):
    def get_route_handler(self) -> Callable[[Request], Awaitable[Response]]:
        original = super().get_route_handler()

        async def handle(request: Request) -> Response:
            return await original(ExactJSONRequest(request.scope, request.receive))

        return handle
