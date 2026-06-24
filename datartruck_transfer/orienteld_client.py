from __future__ import annotations

from typing import Any, Optional

import requests

DEFAULT_BASE_URL = "https://openapi.orienteld.com"


class OrienteldAPIError(Exception):
    def __init__(self, status_code: int, payload: Any):
        self.status_code = status_code
        self.payload = payload
        super().__init__(f"Orienteld API error {status_code}: {payload!r}")


class OrienteldClient:
    """Client for https://openapi.orienteld.com (see openapi/orienteld-openapi.json)."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL, timeout: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = requests.Session()
        self._access_token: Optional[str] = None

    @property
    def access_token(self) -> Optional[str]:
        return self._access_token

    def authenticate(self, user: str, password: str, company: Optional[str] = None) -> str:
        payload: dict = {"user": user, "password": password}
        if company is not None:
            payload["company"] = company
        data = self._request("POST", "/api/authentication", json=payload, auth=False)
        self._access_token = data["accessToken"]
        return self._access_token

    def get_company(self, company_id: int) -> dict:
        return self._request("GET", f"/api/companies/{company_id}")

    def get_drivers(self, skip: int = 0, limit: Optional[int] = None) -> list:
        params = self._pagination_params(skip, limit)
        return self._request("GET", "/api/drivers", params=params)["data"]

    def get_driver(self, driver_id: int) -> dict:
        return self._request("GET", f"/api/drivers/{driver_id}")

    def get_latest_driver_statuses(
        self, driver_id: Optional[int] = None, skip: int = 0, limit: Optional[int] = None
    ) -> list:
        params = self._pagination_params(skip, limit)
        if driver_id is not None:
            params["driver_id"] = driver_id
        return self._request("GET", "/api/latest_driver_statuses", params=params)["data"]

    def get_latest_vehicle_statuses(
        self, vehicle_id: Optional[int] = None, skip: int = 0, limit: Optional[int] = None
    ) -> list:
        params = self._pagination_params(skip, limit)
        if vehicle_id is not None:
            params["vehicleId"] = vehicle_id
        return self._request("GET", "/api/latest_vehicle_statuses", params=params)["data"]

    def get_vehicles(self, skip: int = 0, limit: Optional[int] = None) -> list:
        params = self._pagination_params(skip, limit)
        return self._request("GET", "/api/vehicles", params=params)["data"]

    def get_vehicle(self, vehicle_id: int) -> dict:
        return self._request("GET", f"/api/vehicles/{vehicle_id}")

    @staticmethod
    def _pagination_params(skip: int, limit: Optional[int]) -> dict:
        params: dict = {"skip": skip}
        if limit is not None:
            params["limit"] = limit
        return params

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[dict] = None,
        json: Optional[dict] = None,
        auth: bool = True,
    ) -> Any:
        headers = {}
        if auth:
            if not self._access_token:
                raise RuntimeError("Not authenticated: call authenticate() first")
            headers["Authorization"] = f"Bearer {self._access_token}"

        response = self._session.request(
            method,
            f"{self.base_url}{path}",
            params=params,
            json=json,
            headers=headers,
            timeout=self.timeout,
        )

        if response.status_code >= 400:
            try:
                payload = response.json()
            except ValueError:
                payload = response.text
            raise OrienteldAPIError(response.status_code, payload)

        return response.json() if response.content else None
