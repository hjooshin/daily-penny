from budget_app.decorators import handle_errors
import argparse
import heapq
from typing import Iterable

from budget_app.models import Transaction
from budget_app.services import BudgetService


class CustomArgumentParser(argparse.ArgumentParser):

    def error(self, message: str) -> None:

        self.print_usage()

        self.exit(
            2,
            f"[명령어 오류] {message}\n"
            "[힌트] -help 옵션으로 사용법을 확인하세요.\n"
        )



def print_transactions(
    transactions: Iterable[Transaction]
) -> None:

    count = 0

    print("\n[거래 내역]")
    print("-" * 70)

    for tx in transactions:
        print(
            f"{tx.id} | "
            f"{tx.date} | "
            f"{tx.type} | "
            f"{tx.category} | "
            f"{tx.amount:,}원 | "
            f"{tx.memo}"
        )
        count += 1

    if count == 0:
        print("거래 내역이 없습니다.")

    print("-" * 70)
    print(f"총 {count}건")


def add_command(service: BudgetService) -> None:

    print("\n[새로운 거래 추가]")

    date = input("날짜(YYYY-MM-DD): ")
    type = input("유형(income/expense): ")

    print("\n사용 가능한 카테고리:")
    print(", ".join(service.category_store.find_all()))

    category = input("카테고리: ")
    amount = input("금액: ")
    memo = input("메모(선택): ")
    tags = input("태그(쉼표로 구분): ")

    transaction = service.add_transaction(
        date=date,
        type=type,
        category=category,
        amount=amount,
        memo=memo,
        tags=tags
    )

    print(f"\n[저장 완료] ID: {transaction.id}")




def summary_command(
    service: BudgetService,
    month: str,
    top: int
) -> None:

    result = service.monthly_summary(month, top)

    print("\n" + "=" * 40)
    print(f"{month} 월별 가계부")
    print("=" * 40)

    if result["count"] == 0:
        print("해당 월의 거래 데이터가 없습니다.")

    print(f"총수입: {result['income']:,}원")
    print(f"총지출: {result['expense']:,}원")
    print(f"잔액: {result['balance']:,}원")

    if result["budget"] is not None:
        print(f"\n예산: {result['budget']:,}원")
        print(f"사용률: {result['usage_rate']:.1f}%")

        if result["expense"] > result["budget"]:
            print("[경고] 월 예산을 초과했습니다!")

        else:
            remaining = result["budget"] - result["expense"]
            print(f"남은 예산: {remaining:,}원")

    else:
        print("\n설정된 예산이 없습니다.")

    print(f"\n[카테고리별 지출 TOP {top}]")

    for index, (category, amount) in enumerate(
        result["top_categories"], start=1
    ):
        print(f"{index}. {category}: {amount:,}원")

@handle_errors
def main() -> int:

    parser = CustomArgumentParser(
    description="하루한푼 | 나만의 용돈 기입장"
    )

    parser.add_argument("-help", action="help")

    parser.add_argument(
        "-data-dir",
        "--data-dir",
        default="data",
        help="데이터 저장 폴더"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )

    # add 명령어
    add_parser = subparsers.add_parser(
        "add", help="거래 추가"
    )

    # list 명령어
    list_parser = subparsers.add_parser(
        "list", help="최신 거래 조회"
    )

    list_parser.add_argument(
        "-limit", "--limit",
        type=int,
        default=10
    )

    # search 명령어
    search_parser = subparsers.add_parser(
        "search", help="조건별 거래 검색"
    )

    search_parser.add_argument(
        "-from", "--from",
        dest="from_date"
    )

    search_parser.add_argument(
        "-to", "--to",
        dest="to_date"
    )

    search_parser.add_argument(
        "-category", "--category"
    )

    search_parser.add_argument(
        "-type", "--type",
        choices=["income", "expense"]
    )

    search_parser.add_argument("-q", "--q")
    search_parser.add_argument("-tag", "--tag")

    # summary 명령어
    summary_parser = subparsers.add_parser(
        "summary", help="월별 요약"
    )

    summary_parser.add_argument(
        "-month", "--month", required=True
    )

    summary_parser.add_argument(
        "-top", "--top", type=int, default=5
    )

    summary_parser.add_argument("-help", action="help")

    # budget 명령어
    budget_parser = subparsers.add_parser(
        "budget", help="예산 관리"
    )

    budget_parser.add_argument("-help", action="help")

    budget_sub = budget_parser.add_subparsers(
        dest="budget_command",
        required=True
    )

    set_parser = budget_sub.add_parser("set")

    set_parser.add_argument(
        "-month", "--month", required=True
    )

    set_parser.add_argument(
        "-amount", "--amount", required=True
    )

    set_parser.add_argument("-help", action="help")

    get_parser = budget_sub.add_parser("get")

    get_parser.add_argument(
        "-month", "--month", required=True
    )

    get_parser.add_argument("-help", action="help")


    for command_parser in (
        add_parser,
        list_parser,
        search_parser
    ):
        command_parser.add_argument(
            "-help", action="help"
        )

    # category 명령어
    category_parser = subparsers.add_parser(
        "category",
        help="카테고리 관리"
    )

    category_parser.add_argument("-help", action="help")

    category_sub = category_parser.add_subparsers(
        dest="category_command",
        required=True
    )

    for name in ("add", "list", "remove"):
        command_parser = category_sub.add_parser(name)
        command_parser.add_argument("-help", action="help")

    # update 명령어
    update_parser = subparsers.add_parser(
        "update",
        help="거래 수정"
    )

    update_parser.add_argument("-help", action="help")

    update_parser.add_argument(
        "-id", "--id", required=True
    )

    update_parser.add_argument("-date", "--date")
    update_parser.add_argument("-type", "--type")
    update_parser.add_argument("-category", "--category")
    update_parser.add_argument("-amount", "--amount")
    update_parser.add_argument("-memo", "--memo")
    update_parser.add_argument("-tags", "--tags")

    # delete 명령어
    delete_parser = subparsers.add_parser(
        "delete",
        help="거래 삭제"
    )

    delete_parser.add_argument("-help", action="help")

    delete_parser.add_argument(
        "-id", "--id", required=True
    )


    # import 명령어
    import_parser = subparsers.add_parser(
        "import",
        help="CSV 거래 가져오기"
    )

    import_parser.add_argument("-help", action="help")

    import_parser.add_argument(
        "-from", "--from",
        dest="csv_path",
        required=True
    )

    # export 명령어
    export_parser = subparsers.add_parser(
        "export",
        help="CSV 거래 내보내기"
    )

    export_parser.add_argument("-help", action="help")

    export_parser.add_argument(
        "-out", "--out",
        required=True
    )

    export_parser.add_argument(
        "-month", "--month"
    )

    export_parser.add_argument(
        "-from", "--from",
        dest="from_date"
    )

    export_parser.add_argument(
        "-to", "--to",
        dest="to_date"
    )


    # backup 명령어
    backup_parser = subparsers.add_parser(
        "backup",
        help="가계부 데이터 백업"
    )

    backup_parser.add_argument(
        "-help",
        action="help"
    )


    args = parser.parse_args()

    service = BudgetService(args.data_dir)

    if args.command == "add":
        add_command(service)

    elif args.command == "list":
        transactions = service.list_transactions(
            args.limit
        )
        print_transactions(transactions)

    elif args.command == "search":
        transactions = service.search_transactions(
            from_date=args.from_date,
            to_date=args.to_date,
            category=args.category,
            type=args.type,
            keyword=args.q,
            tag=args.tag
        )

        results = service.sort_transactions(transactions)

        print_transactions(results)

    elif args.command == "summary":
        summary_command(
            service,
            args.month,
            args.top
        )

    elif args.command == "budget":

        if args.budget_command == "set":
            service.set_budget(
                args.month,
                args.amount
            )

            print(
                f"[저장 완료] {args.month} "
                f"예산 {int(args.amount):,}원"
            )

        elif args.budget_command == "get":
            amount = service.get_budget(args.month)

            if amount is None:
                print("설정된 예산이 없습니다.")

            else:
                print(
                    f"{args.month} 예산: {amount:,}원"
                )

    elif args.command == "category":

        if args.category_command == "list":

            print("\n[카테고리 목록]")

            for name in service.list_categories():
                print(f"- {name}")

        elif args.category_command == "add":

            name = input("카테고리명: ").strip()

            service.add_category(name)

            print(f"[저장 완료] category={name}")

        elif args.category_command == "remove":

            name = input("삭제할 카테고리명: ").strip()

            service.remove_category(name)

            print(f"[삭제 완료] category={name}")

    elif args.command == "update":

        if all(
            value is None
            for value in (
                args.date,
                args.type,
                args.category,
                args.amount,
                args.memo,
                args.tags
            )
        ):
            raise ValueError(
                "수정할 항목을 하나 이상 입력하세요."
            )

        tx = service.update_transaction(
            transaction_id=args.id,
            date=args.date,
            type=args.type,
            category=args.category,
            amount=args.amount,
            memo=args.memo,
            tags=args.tags
        )

        print(f"[수정 완료] ID: {tx.id}")

    elif args.command == "delete":

        service.delete_transaction(args.id)

        print(f"[삭제 완료] ID: {args.id}")


    elif args.command == "import":

        count = service.import_csv(args.csv_path)

        print(
            f"[완료] imported={count}, skipped=0"
        )

    elif args.command == "export":

        count = service.export_csv(
            csv_path=args.out,
            month=args.month,
            from_date=args.from_date,
            to_date=args.to_date
        )

        print(
            f"[완료] {args.out} ({count} records)"
        )


    elif args.command == "backup":

        backup_path = service.backup_data()

        print(f"[백업 완료] {backup_path}")


    return 0


    
