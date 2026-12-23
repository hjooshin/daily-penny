from datetime import datetime
from zipfile import ZipFile, ZIP_DEFLATED

import json
from contextlib import ExitStack
from tempfile import TemporaryDirectory
from typing import Iterable

import csv
from pathlib import Path
from tempfile import NamedTemporaryFile
from budget_app.repository import atomic_write

from budget_app.repository import BudgetStore
from budget_app.utils import validate_month

import heapq
from typing import Iterator

from budget_app.models import Transaction
from budget_app.repository import (
    TransactionRepository,
    CategoryStore
)
from budget_app.utils import (
    validate_date,
    validate_type,
    validate_amount
)



class BudgetService:

    def __init__(self, data_dir: str = "data") -> None:
        self.repository = TransactionRepository(data_dir)
        self.category_store = CategoryStore(data_dir)
        self.budget_store = BudgetStore(data_dir)


    def add_transaction(
        self,
        date: str,
        type: str,
        category: str,
        amount: str,
        memo: str = "",
        tags: str = ""
    ) -> Transaction:

        validate_date(date)
        validate_type(type)

        if category not in self.category_store.find_all():
            raise ValueError(
                "등록되지 않은 카테고리입니다."
            )

        validated_amount = validate_amount(amount)

        transaction = Transaction(
            date=date,
            type=type,
            category=category,
            amount=validated_amount,
            memo=memo,
            tags=[
                tag.strip()
                for tag in tags.split(",")
                if tag.strip()
            ]
        )

        self.repository.add(transaction)

        return transaction

    def list_transactions(
        self,
        limit: int = 10
    ) -> list[Transaction]:

        if limit <= 0:
            raise ValueError("조회 건수는 1 이상이어야 합니다.")

        return heapq.nlargest(
            limit,
            self.repository.find_all(),
            key=lambda tx: tx.date
        )

    def search_transactions(
        self,
        from_date: str | None = None,
        to_date: str | None = None,
        category: str | None = None,
        type: str | None = None,
        keyword: str | None = None,
        tag: str | None = None
    ) -> Iterator[Transaction]:

        if from_date:
            validate_date(from_date)

        if to_date:
            validate_date(to_date)

        if from_date and to_date and from_date > to_date:
            raise ValueError("시작일은 종료일보다 늦을 수 없습니다.")

        if type:
            validate_type(type)

        for tx in self.repository.find_all():

            if from_date and tx.date < from_date:
                continue

            if to_date and tx.date > to_date:
                continue

            if category and tx.category != category:
                continue

            if type and tx.type != type:
                continue

            if keyword and keyword.lower() not in tx.memo.lower():
                continue

            if tag and tag not in tx.tags:
                continue

            yield tx

    def set_budget(self, month: str, amount: str) -> None:
        validate_month(month)

        validated_amount = validate_amount(amount)

        self.budget_store.set(month, validated_amount)

    def get_budget(self, month: str) -> int | None:
        validate_month(month)

        return self.budget_store.get(month)

    def monthly_summary(
        self,
        month: str,
        top: int = 5
    ) -> dict:

        validate_month(month)

        if top <= 0:
            raise ValueError("TOP 건수는 1 이상이어야 합니다.")

        income = 0
        expense = 0
        count = 0
        categories: dict[str, int] = {}

        for tx in self.repository.find_all():

            if not tx.date.startswith(month + "-"):
                continue

            count += 1

            if tx.type == "income":
                income += tx.amount

            elif tx.type == "expense":
                expense += tx.amount

                categories[tx.category] = (
                    categories.get(tx.category, 0)
                    + tx.amount
                )

        top_categories = sorted(
            categories.items(),
            key=lambda item: item[1],
            reverse=True
        )[:top]

        budget = self.budget_store.get(month)

        usage_rate = (
            expense / budget * 100
            if budget is not None else None
        )

        return {
            "month": month,
            "count": count,
            "income": income,
            "expense": expense,
            "balance": income - expense,
            "budget": budget,
            "usage_rate": usage_rate,
            "top_categories": top_categories
        }


    def add_category(self, name: str) -> None:
        self.category_store.add(name)

    def list_categories(self) -> list[str]:
        return self.category_store.find_all()

    def remove_category(self, name: str) -> None:

        name = name.strip()

        for tx in self.repository.find_all():
            if tx.category == name:
                raise ValueError(
                    "거래에서 사용 중인 카테고리는 "
                    "삭제할 수 없습니다."
                )

        self.category_store.remove(name)

    def update_transaction(
        self,
        transaction_id: str,
        date: str | None = None,
        type: str | None = None,
        category: str | None = None,
        amount: str | None = None,
        memo: str | None = None,
        tags: str | None = None
    ) -> Transaction:

        tx = self.repository.find_by_id(transaction_id)

        if date is not None:
            tx.date = validate_date(date)

        if type is not None:
            tx.type = validate_type(type)

        if category is not None:

            if category not in self.category_store.find_all():
                raise ValueError(
                    "등록되지 않은 카테고리입니다."
                )

            tx.category = category

        if amount is not None:
            tx.amount = validate_amount(amount)

        if memo is not None:
            tx.memo = memo

        if tags is not None:
            tx.tags = [
                tag.strip()
                for tag in tags.split(",")
                if tag.strip()
            ]

        self.repository.update(tx)

        return tx

    def delete_transaction(
        self,
        transaction_id: str
    ) -> None:

        self.repository.delete(transaction_id)

    
    def import_csv(self, csv_path: str) -> int:

        count = 0

        required_fields = {
            "date", "type", "category", "amount"
        }

        categories = set(self.category_store.find_all())

        def records() -> Iterator[dict]:
            nonlocal count

            # 기존 거래 유지
            for tx in self.repository.find_all():
                yield tx.to_dict()

            # CSV 파일 읽기
            with open(
                csv_path,
                "r",
                encoding="utf-8-sig",
                newline=""
            ) as file:

                reader = csv.DictReader(file, strict=True)

                if not required_fields.issubset(
                    reader.fieldnames or []
                ):
                    raise ValueError(
                        "CSV 필수 헤더가 누락되었습니다."
                    )

                for row in reader:

                    try:
                        if None in row or any(
                            row.get(field) is None
                            for field in required_fields
                        ):
                            raise ValueError(
                                "CSV 열 개수가 올바르지 않습니다."
                            )

                        date = validate_date(row["date"])
                        type = validate_type(row["type"])
                        amount = validate_amount(row["amount"])
                        category = row["category"]

                        if category not in categories:
                            raise ValueError(
                                f"등록되지 않은 카테고리: {category}"
                            )

                        tx = Transaction(
                            date=date,
                            type=type,
                            category=category,
                            amount=amount,
                            memo=row.get("memo") or "",
                            tags=[
                                tag.strip()
                                for tag in (
                                    row.get("tags") or ""
                                ).split(",")
                                if tag.strip()
                            ]
                        )

                        count += 1

                        yield tx.to_dict()

                    except ValueError as error:
                        raise ValueError(
                            f"CSV {reader.line_num}번째 줄: {error}"
                        ) from error

        try:
            atomic_write(
                self.repository.file_path,
                records()
            )

        except csv.Error as error:
            raise ValueError(
                f"CSV 형식 오류: {error}"
            ) from error

        return count

    
    def export_csv(
        self,
        csv_path: str,
        month: str | None = None,
        from_date: str | None = None,
        to_date: str | None = None
    ) -> int:

        if month:
            validate_month(month)

            if from_date or to_date:
                raise ValueError(
                    "월별 또는 기간별 조건 중 하나만 선택하세요."
                )

        elif from_date and to_date:
            validate_date(from_date)
            validate_date(to_date)

            if from_date > to_date:
                raise ValueError(
                    "시작일은 종료일보다 늦을 수 없습니다."
                )

        else:
            raise ValueError(
                "월 또는 시작일과 종료일을 입력하세요."
            )

        output_path = Path(csv_path)

        if output_path.suffix.lower() != ".csv":
            raise ValueError(
                "출력 파일의 확장자는 .csv여야 합니다."
            )

        fields = [
            "date",
            "type",
            "category",
            "amount",
            "memo",
            "tags"
        ]

        count = 0
        temp_path = None

        try:
            with NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="",
                dir=output_path.parent,
                delete=False
            ) as file:

                temp_path = Path(file.name)

                writer = csv.DictWriter(
                    file,
                    fieldnames=fields
                )

                writer.writeheader()

                for tx in self.repository.find_all():

                    if month and not tx.date.startswith(
                        month + "-"
                    ):
                        continue

                    if from_date and tx.date < from_date:
                        continue

                    if to_date and tx.date > to_date:
                        continue

                    writer.writerow({
                        "date": tx.date,
                        "type": tx.type,
                        "category": tx.category,
                        "amount": tx.amount,
                        "memo": tx.memo,
                        "tags": ",".join(tx.tags)
                    })

                    count += 1

            temp_path.replace(output_path)

        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

        return count


    def sort_transactions(
        self,
        transactions: Iterable[Transaction]
    ) -> Iterator[Transaction]:

        chunk_size = 1000
        chunk: list[Transaction] = []

        with TemporaryDirectory() as temp_dir:

            folder = Path(temp_dir)
            paths: list[Path] = []

            def write_chunk() -> None:

                chunk.sort(
                    key=lambda tx: tx.date,
                    reverse=True
                )

                path = folder / f"chunk-{len(paths)}.jsonl"

                atomic_write(
                    path,
                    (tx.to_dict() for tx in chunk)
                )

                paths.append(path)
                chunk.clear()

            for tx in transactions:
                chunk.append(tx)

                if len(chunk) >= chunk_size:
                    write_chunk()

            if chunk:
                write_chunk()

            def merge_runs(
                run_paths: list[Path]
            ) -> Iterator[Transaction]:

                with ExitStack() as stack:

                    streams = []

                    for path in run_paths:
                        file = stack.enter_context(
                            path.open("r", encoding="utf-8")
                        )

                        streams.append(
                            map(
                                Transaction.from_dict,
                                map(json.loads, file)
                            )
                        )

                    yield from heapq.merge(
                        *streams,
                        key=lambda tx: tx.date,
                        reverse=True
                    )

            round_number = 0

            while len(paths) > 32:

                merged_paths = []

                for start in range(0, len(paths), 32):

                    group = paths[start:start + 32]

                    merged_path = folder / (
                        f"merge-{round_number}-{start}.jsonl"
                    )

                    atomic_write(
                        merged_path,
                        (
                            tx.to_dict()
                            for tx in merge_runs(group)
                        )
                    )

                    merged_paths.append(merged_path)

                    for old_path in group:
                        old_path.unlink()

                paths = merged_paths
                round_number += 1

            yield from merge_runs(paths)

    
    def backup_data(self) -> Path:

        backup_dir = (
            self.repository.data_dir / "backups"
        )

        backup_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        backup_path = (
            backup_dir /
            f"backup_{timestamp}.zip"
        )

        files = [
            self.repository.file_path,
            self.category_store.file_path,
            self.budget_store.file_path
        ]

        temp_path = None

        try:
            with NamedTemporaryFile(
                dir=backup_dir,
                delete=False
            ) as file:
                temp_path = Path(file.name)

            with ZipFile(
                temp_path,
                "w",
                compression=ZIP_DEFLATED
            ) as archive:

                for file_path in files:
                    archive.write(
                        file_path,
                        arcname=file_path.name
                    )

            temp_path.replace(backup_path)

        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

        return backup_path

