"""Авторизація та доступ до Google Sheets через сервісний акаунт.

Очікувана структура кожної таблиці tenant'а (назви аркушів та колонки в першому рядку):

  customers : customer_id | name | phone | manager_id | typical_product | notes
  orders    : order_id | customer_id | order_date(YYYY-MM-DD) | product | amount
  managers  : manager_id | name | chat_id | role(owner|manager)
  outcomes  : created_at(ISO) | customer_id | manager_id | outcome | note
"""

from __future__ import annotations

import gspread
from google.oauth2.service_account import Credentials

_SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


class SheetsClient:
    """Тонка обгортка над gspread із кешем відкритих таблиць.

    Авторизація лінива: ключ сервісного акаунта читається лише при першому запиті до
    Sheets. Завдяки цьому бот стартує навіть до налаштування GCP (напр. для `/start`).
    """

    def __init__(self, credentials_file: str) -> None:
        self._credentials_file = credentials_file
        self._gc: gspread.Client | None = None
        self._spreadsheets: dict[str, gspread.Spreadsheet] = {}

    def _authorize(self) -> gspread.Client:
        if self._gc is None:
            creds = Credentials.from_service_account_file(
                self._credentials_file, scopes=_SCOPES
            )
            self._gc = gspread.authorize(creds)
        return self._gc

    def _spreadsheet(self, spreadsheet_id: str) -> gspread.Spreadsheet:
        if spreadsheet_id not in self._spreadsheets:
            self._spreadsheets[spreadsheet_id] = self._authorize().open_by_key(spreadsheet_id)
        return self._spreadsheets[spreadsheet_id]

    def worksheet(self, spreadsheet_id: str, name: str) -> gspread.Worksheet:
        return self._spreadsheet(spreadsheet_id).worksheet(name)

    def read_records(self, spreadsheet_id: str, name: str) -> list[dict]:
        """Усі рядки аркуша як список словників (ключі — заголовки колонок)."""
        return self.worksheet(spreadsheet_id, name).get_all_records()

    def append_row(self, spreadsheet_id: str, name: str, row: list) -> None:
        self.worksheet(spreadsheet_id, name).append_row(row, value_input_option="USER_ENTERED")
