
import unittest
import csv

from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from budget_app.models import Transaction
from budget_app.services import BudgetService


class TestBudgetService(unittest.TestCase):

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.service = BudgetService(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def add_sample(self):
        return self.service.add_transaction(
            date="2026-12-23",
            type="expense",
            category="book",
            amount="18000",
            memo="디자인싱킹 도서",
            tags="독서,교육"
        )

    # 1. 거래 추가
    def test_add_transaction(self):
        tx = self.add_sample()

        self.assertEqual(tx.amount, 18000)
        self.assertEqual(tx.category, "book")
        self.assertTrue(tx.id)

    # 2. 영구 저장 및 목록 조회
    def test_list_transactions(self):
        self.add_sample()

        reopened = BudgetService(self.temp_dir.name)

        results = reopened.list_transactions()

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].amount, 18000)

    # 3. 거래 검색
    def test_search_transactions(self):
        self.add_sample()

        results = list(
            self.service.search_transactions(
                category="book",
                tag="독서"
            )
        )

        self.assertEqual(len(results), 1)

    # 4. 거래 수정
    def test_update_transaction(self):
        tx = self.add_sample()

        updated = self.service.update_transaction(
            tx.id,
            amount="20000",
            memo="수정된 메모"
        )

        self.assertEqual(updated.id, tx.id)

        saved = self.service.repository.find_by_id(tx.id)

        self.assertEqual(saved.amount, 20000)
        self.assertEqual(saved.memo, "수정된 메모")

    # 5. 거래 삭제
    def test_delete_transaction(self):
        tx = self.add_sample()

        self.service.delete_transaction(tx.id)

        results = self.service.list_transactions()

        self.assertEqual(len(results), 0)

    # 6. 월별 요약 및 예산
    def test_monthly_summary(self):
        self.add_sample()

        self.service.set_budget(
            "2026-12", "10000"
        )

        result = self.service.monthly_summary(
            "2026-12"
        )

        self.assertEqual(result["expense"], 18000)
        self.assertEqual(result["balance"], -18000)
        self.assertEqual(result["budget"], 10000)
        self.assertAlmostEqual(
            result["usage_rate"], 180.0
        )

    # 7. 카테고리 관리
    def test_category(self):
        self.service.add_category("coffee")

        self.assertIn(
            "coffee",
            self.service.list_categories()
        )

        self.service.remove_category("coffee")

        self.assertNotIn(
            "coffee",
            self.service.list_categories()
        )

    # 8. 사용 중 카테고리 삭제 방지
    def test_category_in_use(self):
        self.add_sample()

        with self.assertRaises(ValueError):
            self.service.remove_category("book")

    # 9. 잘못된 금액 검증
    def test_invalid_amount(self):

        with self.assertRaises(ValueError):

            self.service.add_transaction(
                date="2026-12-23",
                type="expense",
                category="book",
                amount="-10000"
            )

    # 10. 존재하지 않는 ID
    def test_missing_id(self):

        with self.assertRaises(ValueError):
            self.service.delete_transaction("invalid-id")

    # 11. CSV 내보내기 및 가져오기
    def test_csv_import_export(self):
        self.add_sample()

        path = str(
            Path(self.temp_dir.name) / "test.csv"
        )

        exported = self.service.export_csv(
            path,
            month="2026-12"
        )

        self.assertEqual(exported, 1)

        imported = self.service.import_csv(path)

        self.assertEqual(imported, 1)

        self.assertEqual(
            len(self.service.list_transactions()),
            2
        )

    # 12. 잘못된 CSV 가져오기 취소
    def test_import_rollback(self):
        self.add_sample()

        path = Path(self.temp_dir.name) / "invalid.csv"

        with path.open(
            "w", encoding="utf-8", newline=""
        ) as file:

            writer = csv.writer(file)

            writer.writerow(
                ["date", "type", "category", "amount"]
            )

            writer.writerow(
                ["2026-12-23", "expense", "book", "10000"]
            )

            writer.writerow(
                ["2026-12-24", "expense", "book", "-5000"]
            )

        with self.assertRaises(ValueError):
            self.service.import_csv(str(path))

        self.assertEqual(
            len(self.service.list_transactions()),
            1
        )

    # 13. 백업 기능
    def test_backup(self):
        path = self.service.backup_data()

        self.assertTrue(path.exists())

        with ZipFile(path) as archive:

            self.assertEqual(
                set(archive.namelist()),
                {
                    "transactions.jsonl",
                    "categories.jsonl",
                    "budgets.jsonl"
                }
            )

    # 14. 대용량 검색 정렬
    def test_streaming_sort(self):

        transactions = (
            Transaction(
                date=f"2026-12-{i % 28 + 1:02d}",
                type="expense",
                category="book",
                amount=1000
            )
            for i in range(1002)
        )

        results = list(
            self.service.sort_transactions(transactions)
        )

        dates = [tx.date for tx in results]

        self.assertEqual(len(dates), 1002)

        self.assertEqual(
            dates,
            sorted(dates, reverse=True)
        )


if __name__ == "__main__":
    unittest.main()
