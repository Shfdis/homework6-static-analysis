from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse


class Account:
    def __init__(self, login: str) -> None:
        self.storage: IAccountDataSource | None = None
        self.login = login
        self.active_session: int | None = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> int | None:
        return self.active_session

    @staticmethod
    def _handle_response(
        response: OperationResponse,
        direct_codes: dict[int, OperationResponse],
        numeric_codes: tuple[int, ...],
    ) -> OperationResponse:
        direct_response = direct_codes.get(response.code)
        if direct_response is not None:
            return direct_response
        if response.code == OperationResponse.UNDEFINED_ERROR:
            return response
        if response.code in numeric_codes and isinstance(response.body, float):
            return OperationResponse(response.code, response.body)
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def withdraw(self, amount: float) -> OperationResponse:
        source = self.storage
        session = self.active_session
        if source is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = source.withdraw(self.login, session, amount)
        return self._handle_response(
            response,
            {
                OperationResponse.CONNECTION_ERROR: (
                    OperationResponse.CONNECTION_ERROR_RESPONSE
                ),
                OperationResponse.INCORRECT_SESSION: (
                    OperationResponse.INCORRECT_SESSION_RESPONSE
                ),
                OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED_RESPONSE,
            },
            (OperationResponse.NO_MONEY, OperationResponse.SUCCEED),
        )

    def deposit(self, amount: float) -> OperationResponse:
        source = self.storage
        session = self.active_session
        if source is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = source.deposit(self.login, session, amount)
        return self._handle_response(
            response,
            {
                OperationResponse.CONNECTION_ERROR: (
                    OperationResponse.CONNECTION_ERROR_RESPONSE
                ),
                OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED_RESPONSE,
            },
            (OperationResponse.SUCCEED,),
        )

    def get_balance(self) -> OperationResponse:
        source = self.storage
        session = self.active_session
        if source is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = source.get_balance(self.login, session)
        if response.code == OperationResponse.INCORRECT_SESSION:
            return OperationResponse(OperationResponse.INCORRECT_SESSION)
        return self._handle_response(
            response,
            {
                OperationResponse.CONNECTION_ERROR: (
                    OperationResponse.CONNECTION_ERROR_RESPONSE
                ),
                OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED_RESPONSE,
            },
            (OperationResponse.SUCCEED,),
        )

    def init_data_storage(self, accounts_data: IAccountDataSource) -> None:
        self.storage = accounts_data
