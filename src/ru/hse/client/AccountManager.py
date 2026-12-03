from collections import deque
from threading import Lock
from typing import Optional

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


class AccountManager:
    def __init__(
        self,
        serv: IAuthorizationSource | None,
        server_accounts_data: IAccountDataSource | None,
    ) -> None:
        self.server_auth_data: IAuthorizationSource | None = None
        self.server_accounts_data: IAccountDataSource | None = None
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str | None = None) -> Optional[str]:
        return f"encoded_{password}" if password else None

    def init(
        self,
        auth_source: IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ) -> None:
        if self.server_auth_data or self.server_accounts_data:
            raise OperationException(
                OperationResponse(code=OperationResponse.ALREADY_INITIATED)
            )
        if not auth_source or not data_source:
            raise OperationException(
                OperationResponse(code=OperationResponse.NULL_ARGUMENT)
            )
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str | None, password: str | None) -> Optional[Account]:
        if not login or not password:
            self._record_code(OperationResponse.NULL_ARGUMENT)
            return None

        with self.accounts_lock:
            if login in self.active_accounts:
                self._record_code(OperationResponse.ALREADY_INITIATED)
                return None

            hashed = self.get_encoded_password(password)
            if hashed is None:
                self._record_code(OperationResponse.NULL_ARGUMENT)
                return None
            response = self.call_register(login, hashed)
            if response.code == OperationResponse.SUCCEED:
                account = response.body
                self.active_accounts[login] = account
                return account

            self.register_exception(OperationException(response))
            return None

    def login(self, login: str | None, password: str | None) -> Optional[Account]:
        if not login or not password:
            self._record_code(OperationResponse.NULL_ARGUMENT)
            return None

        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account:
                self._record_code(
                    OperationResponse.ALREADY_LOGGED,
                    active_account.active_session,
                )
                return None

            hashed = self.get_encoded_password(password)
            if hashed is None:
                self._record_code(OperationResponse.NULL_ARGUMENT)
                return None
            response = self.call_login(login, hashed)
            if response.code == OperationResponse.SUCCEED:
                account = response.body
                self.active_accounts[login] = account
                return account

            self.register_exception(OperationException(response))
            return None

    def _account_response(self, login: str, session: int) -> OperationResponse:
        account = Account(login)
        account.active_session = session
        account.init_data_storage(self._data_source())
        return OperationResponse(code=OperationResponse.SUCCEED, body=account)

    @staticmethod
    def _forward_or_unexpected(
        response: OperationResponse, accepted_codes: tuple[int, ...]
    ) -> OperationResponse:
        if response.code in accepted_codes:
            return response
        return OperationResponse(
            code=OperationResponse.INCORRECT_RESPONSE, body=response
        )

    def call_register(self, login: str, password: str) -> OperationResponse:
        response = self._auth_source().register(login, password)
        if response.code == OperationResponse.SUCCEED:
            answer = response.body
            if isinstance(answer, int):
                return self._account_response(login, answer)
        return self._forward_or_unexpected(
            response,
            (
                OperationResponse.CONNECTION_ERROR,
                OperationResponse.UNDEFINED_ERROR,
                OperationResponse.ALREADY_INITIATED,
            ),
        )

    def call_login(self, login: str, password: str) -> OperationResponse:
        response = self._auth_source().login(login, password)
        if response.code == OperationResponse.SUCCEED:
            answer = response.body
            if isinstance(answer, int):
                return self._account_response(login, answer)
        return self._forward_or_unexpected(
            response,
            (
                OperationResponse.CONNECTION_ERROR,
                OperationResponse.UNDEFINED_ERROR,
                OperationResponse.NO_USER_INCORRECT_PASSWORD,
                OperationResponse.ALREADY_LOGGED,
            ),
        )

    def call_logout(self, account: Account) -> OperationResponse:
        session = account.get_active_session()
        if not isinstance(session, int):
            return OperationResponse(code=OperationResponse.NOT_LOGGED)
        response = self._auth_source().logout(account.get_login(), session)
        return self._forward_or_unexpected(
            response,
            (
                OperationResponse.SUCCEED,
                OperationResponse.CONNECTION_ERROR,
                OperationResponse.UNDEFINED_ERROR,
                OperationResponse.NOT_LOGGED,
                OperationResponse.INCORRECT_SESSION,
            ),
        )

    def logout(self, account: Account | None) -> bool:
        if not account or not account.get_login():
            self._record_code(OperationResponse.NULL_ARGUMENT)
            return False
        active_account = self.active_accounts.get(account.get_login())
        if not active_account:
            self._record_code(OperationResponse.NOT_LOGGED)
            return False

        response = self.call_logout(active_account)
        if response.code == OperationResponse.SUCCEED:
            del self.active_accounts[account.get_login()]
            return True
        self.register_exception(OperationException(response))
        return False

    def _record_code(self, code: int, body: object = None) -> None:
        self.register_exception(OperationException(OperationResponse(code, body)))

    def _auth_source(self) -> IAuthorizationSource:
        if self.server_auth_data is None:
            raise OperationException(
                OperationResponse(code=OperationResponse.NULL_ARGUMENT)
            )
        return self.server_auth_data

    def _data_source(self) -> IAccountDataSource:
        if self.server_accounts_data is None:
            raise OperationException(
                OperationResponse(code=OperationResponse.NULL_ARGUMENT)
            )
        return self.server_accounts_data

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)
