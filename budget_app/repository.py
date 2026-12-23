
from tempfile import NamedTemporaryFile
from typing import Iterable

import json
from pathlib import Path
from typing import Iterator

from budget_app.models import Transaction


def atomic_write(
    file_path: Path,
    records: Iterable[dict]
) -> None:

    temp_path = None

    try:
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=file_path.parent,
            delete=False
        ) as file:

            temp_path = Path(file.name)

            for record in records:
                file.write(
                    json.dumps(
                        record,
                        ensure_ascii=False
                    ) + "\n"
                )

        temp_path.replace(file_path)

    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


class TransactionRepository:

    def __init__(self, data_dir: str = "data") -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.file_path = self.data_dir / "transactions.jsonl"
        self.file_path.touch(exist_ok=True)

    def add(self, transaction: Transaction) -> None:
        with self.file_path.open("a", encoding="utf-8") as file:
            file.write(
                json.dumps(
                    transaction.to_dict(),
                    ensure_ascii=False
                ) + "\n"
            )

    def find_all(self) -> Iterator[Transaction]:
        with self.file_path.open("r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    data = json.loads(line)
                    yield Transaction.from_dict(data)


    def find_by_id(self, transaction_id: str) -> Transaction:

        for tx in self.find_all():
            if tx.id == transaction_id:
                return tx

        raise ValueError("존재하지 않는 거래 ID입니다.")

    def update(self, transaction: Transaction) -> None:

        def records() -> Iterator[dict]:

            for tx in self.find_all():
                if tx.id == transaction.id:
                    yield transaction.to_dict()
                else:
                    yield tx.to_dict()

        self.find_by_id(transaction.id)
        atomic_write(self.file_path, records())

    def delete(self, transaction_id: str) -> None:

        self.find_by_id(transaction_id)

        records = (
            tx.to_dict()
            for tx in self.find_all()
            if tx.id != transaction_id
        )

        atomic_write(self.file_path, records)


class CategoryStore:

    def __init__(self, data_dir: str = "data") -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.file_path = self.data_dir / "categories.jsonl"

        if not self.file_path.exists() or self.file_path.stat().st_size == 0:
            default_categories = [
                "salary",
                "allowance",
                "food",
                "transport",
                "book",
                "stationery",
                "culture",
                "education",
                "shopping",
                "rent",
                "other"
            ]

            with self.file_path.open("w", encoding="utf-8") as file:
                for category in default_categories:
                    file.write(
                        json.dumps(
                            {"name": category},
                            ensure_ascii=False
                        ) + "\n"
                    )

    def find_all(self) -> list[str]:
        with self.file_path.open("r", encoding="utf-8") as file:
            return [
                json.loads(line)["name"]
                for line in file
                if line.strip()
            ]

    def add(self, name: str) -> None:

        name = name.strip()

        if not name:
            raise ValueError("카테고리명을 입력하세요.")

        categories = self.find_all()

        if name in categories:
            raise ValueError("이미 존재하는 카테고리입니다.")

        categories.append(name)

        atomic_write(
            self.file_path,
            ({"name": item} for item in categories)
        )

    def remove(self, name: str) -> None:

        categories = self.find_all()

        if name not in categories:
            raise ValueError("존재하지 않는 카테고리입니다.")

        if len(categories) == 1:
            raise ValueError(
                "최소 한 개의 카테고리는 필요합니다."
            )

        categories.remove(name)

        atomic_write(
            self.file_path,
            ({"name": item} for item in categories)
        )



class BudgetStore:

    def __init__(self, data_dir: str = "data") -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.file_path = self.data_dir / "budgets.jsonl"
        self.file_path.touch(exist_ok=True)

    def find_all(self) -> dict[str, int]:
        budgets = {}

        with self.file_path.open("r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    data = json.loads(line)
                    budgets[data["month"]] = data["amount"]

        return budgets

    def get(self, month: str) -> int | None:
        return self.find_all().get(month)

    def set(self, month: str, amount: int) -> None:
        budgets = self.find_all()
        budgets[month] = amount

        temp_path = self.file_path.with_suffix(".tmp")

        with temp_path.open("w", encoding="utf-8") as file:
            for month, amount in budgets.items():
                file.write(
                    json.dumps({
                        "month": month,
                        "amount": amount
                    }) + "\n"
                )

        temp_path.replace(self.file_path)

