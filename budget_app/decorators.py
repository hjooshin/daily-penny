
import sys

from functools import wraps
from typing import Callable, ParamSpec


P = ParamSpec("P")


def handle_errors(
    func: Callable[P, int]
) -> Callable[P, int]:

    @wraps(func)
    def wrapper(
        *args: P.args,
        **kwargs: P.kwargs
    ) -> int:

        try:
            return func(*args, **kwargs)

        except ValueError as error:
            print(f"[오류] {error}", file=sys.stderr)
            print(
                "[힌트] 입력값과 데이터 형식을 확인하세요.",
                file=sys.stderr
            )
            return 1

        except OSError as error:
            print(f"[파일 오류] {error}", file=sys.stderr)
            print(
                "[힌트] 파일 경로와 접근 권한을 확인하세요.",
                file=sys.stderr
            )
            return 1

        except EOFError:
            print("[오류] 입력이 종료되었습니다.", file=sys.stderr)
            print("[힌트] 명령어를 다시 실행하세요.", file=sys.stderr)
            return 1

        except KeyboardInterrupt:
            print("\n[취소] 사용자가 작업을 취소했습니다.")
            return 130

        except Exception as error:
            print(
                f"[시스템 오류] {type(error).__name__}: {error}",
                file=sys.stderr
            )
            print(
                "[힌트] 프로그램 코드와 저장 데이터를 확인하세요.",
                file=sys.stderr
            )
            return 1

    return wrapper
