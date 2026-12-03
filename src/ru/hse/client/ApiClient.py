import subprocess
from shutil import which

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse


class ApiClient(IAccountDataSource, IAuthorizationSource):
    def __init__(self, url: str):
        self.connection_uri = url

    def _post(self, path: str, body: dict[str, str | int | float]) -> OperationResponse:
        try:
            response = requests.post(
                f"{self.connection_uri}{path}",
                json=body,
                headers={"Content-Type": "application/json"},
                timeout=10.0,
            )
            response.raise_for_status()
            return OperationResponse.from_string(response.text)
        except (requests.ConnectionError, requests.Timeout) as error:
            return OperationResponse(OperationResponse.CONNECTION_ERROR, str(error))
        except Exception as error:
            return OperationResponse(OperationResponse.UNDEFINED_ERROR, str(error))

    def withdraw(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/withdraw",
            {"login": login, "session": session, "amount": balance},
        )

    def deposit(self, login: str, session: int, amount: float) -> OperationResponse:
        return self._post(
            "/account/deposit",
            {"login": login, "session": session, "amount": amount},
        )

    def get_balance(self, login: str, session: int) -> OperationResponse:
        return self._post("/account/balance", {"login": login, "session": session})

    def register(self, login: str, password: str) -> OperationResponse:
        return self._post("/register", {"login": login, "password": password})

    def login(self, login: str, password: str) -> OperationResponse:
        return self._post("/login", {"login": login, "password": password})

    def logout(self, login: str, active_session: int) -> OperationResponse:
        return self._post(
            "/account/logout", {"login": login, "session": active_session}
        )

    def ping(self, host: str, retry_count: int) -> bool:
        executable = which("ping")
        if executable is None:
            return False
        for _ in range(max(1, retry_count)):
            try:
                result = subprocess.run(
                    [executable, "-c", "1", "--", host],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5,
                    check=False,
                )
            except (OSError, subprocess.TimeoutExpired):
                continue
            if result.returncode == 0:
                return True
        return False
