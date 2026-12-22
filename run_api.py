# -*- coding: utf-8 -*-
"""
API 自动化测试统一执行入口

与 run.py（UI 执行入口）的关系：
  - run.py 是 UI 框架入口，参数偏向浏览器、截图、登录方式切换
  - run_api.py 是 API 框架入口，参数偏向 Schema 校验、并发、接口级重试

核心差异：
  - --api-schema    开启 Schema 契约校验（UI 不需要）
  - 结果目录默认 allure-results-api（与 UI 分离）
  - 不涉及 browser / screenshot / api-login 等 UI 专属能力
"""
import os
import sys
import argparse
import shutil
import subprocess
from datetime import datetime

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from common.env_manager import EnvManager
ENV_VAR = EnvManager.ENV_VAR


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="API 自动化测试统一执行入口",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    group_target = parser.add_argument_group("执行范围")
    group_target.add_argument("-e", "--env", default=None,
                              help="测试环境（dev/test/staging/prod）")
    group_target.add_argument("-m", "--marker", default=None,
                              help="按标签筛选")
    group_target.add_argument("-k", "--keyword", default=None,
                              help="按用例名关键字筛选")
    group_target.add_argument("-f", "--file", default="api_testcases",
                              help="指定用例目录或文件（默认 api_testcases）")

    group_run = parser.add_argument_group("执行方式")
    group_run.add_argument("-n", "--workers", type=int, default=None,
                            help="并行进程数")
    group_run.add_argument("--reruns", type=int, default=None,
                            help="失败重跑次数")
    group_run.add_argument("--reruns-delay", type=int, default=1,
                           help="重跑前等待秒数")
    group_run.add_argument("-x", "--exitfirst", action="store_true",
                           help="首个失败即停止")
    group_run.add_argument("--testmon", action="store_true",
                           help="增量执行")
    group_run.add_argument("-s", "--show-output", action="store_true",
                           help="显示用例内 print")

    group_api = parser.add_argument_group("API 专属")
    group_api.add_argument("--api-schema", action="store_true",
                           help="开启响应 Schema 契约校验")

    group_report = parser.add_argument_group("报告与清理")
    group_report.add_argument("--results-dir", default="allure-results-api",
                              help="Allure 原始结果目录（默认 allure-results-api）")
    group_report.add_argument("--report-dir", default="allure-report-api",
                              help="Allure HTML 报告目录（默认 allure-report-api）")
    group_report.add_argument("--no-report", action="store_true",
                              help="不生成、不打开 HTML 报告")
    group_report.add_argument("--clean", action="store_true",
                              help="执行前清理历史结果与报告")
    group_report.add_argument("--notify", action="store_true",
                              help="执行后发送通知")
    group_report.add_argument("--notify-only", action="store_true",
                              help="不跑测试，直接读取结果发通知")

    group_help = parser.add_argument_group("辅助")
    group_help.add_argument("--list-envs", action="store_true",
                            help="列出全部可用环境后退出")

    return parser


def list_envs():
    mgr = EnvManager()
    print("可用环境：")
    for env in mgr.available_envs:
        mark = "（当前）" if env == mgr.current_env else ""
        print(f"  - {env}{mark}")


def clean_artifacts(results_dir: str, report_dir: str):
    for d in (results_dir, report_dir):
        if os.path.isdir(d):
            shutil.rmtree(d, ignore_errors=True)
            print(f"  已清理: {d}")


def build_pytest_cmd(args, extra_args) -> list:
    api_root_dir = os.path.join(ROOT_DIR, "api_testcases").replace("\\", "/")
    cmd = [sys.executable, "-m", "pytest",
           f"--rootdir={api_root_dir}",
           "-c", os.path.join(api_root_dir, "pytest.ini"),
           "--override-ini", f"alluredir={args.results_dir}",
           "--override-ini", "testpaths="]
    if args.marker:
        cmd += ["-m", args.marker]
    elif args.no_report:
        cmd += ["-m", "not skip_ci"]
    if args.keyword:
        cmd += ["-k", args.keyword]
    if args.workers:
        cmd += ["-n", str(args.workers)]
    if args.reruns is not None:
        cmd += ["--reruns", str(args.reruns),
                "--reruns-delay", str(args.reruns_delay)]
    if args.exitfirst:
        cmd += ["-x"]
    if args.testmon:
        cmd += ["--testmon"]
    if args.show_output:
        cmd += ["-s"]
    if args.api_schema:
        cmd += ["--api-schema"]
    if args.file == "api_testcases":
        cmd += [api_root_dir]
    elif os.path.isabs(args.file):
        cmd += [args.file]
    elif args.file.replace("\\", "/").startswith("api_testcases/"):
        cmd += [os.path.join(ROOT_DIR, args.file)]
    else:
        cmd += [os.path.join(api_root_dir, args.file)]
    cmd += list(extra_args or [])
    return cmd


def generate_report(results_dir: str, report_dir: str):
    allure_bin = shutil.which("allure")
    if not allure_bin:
        print("  [跳过] 未检测到 allure 命令行，无法生成 HTML 报告。")
        return None
    abs_report_dir = os.path.abspath(report_dir)
    proc = subprocess.run(
        [allure_bin, "generate", results_dir, "-o", abs_report_dir, "--clean"],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        print(f"  [失败] 报告生成失败: {proc.stderr.strip()[:300]}")
        return None
    return os.path.abspath(os.path.join(report_dir, "index.html"))


def send_notification(results_dir: str, report_path: str):
    from common.notifier import TestNotifier, parse_allure_results
    from common.env_manager import config

    result = parse_allure_results(results_dir)
    result.env = config.current_env
    result.report_url = os.getenv("ALLURE_REPORT_URL", "") or (report_path or "")
    result.commit_author = os.getenv("CI_COMMIT_AUTHOR", "")
    result.commit_msg = os.getenv("CI_COMMIT_MSG", "")
    result.pipeline_id = os.getenv("CI_PIPELINE_ID", "")
    TestNotifier().send(result)


def main():
    parser = build_parser()
    args, extra_args = parser.parse_known_args()

    if args.list_envs:
        list_envs()
        return

    if args.notify_only:
        if args.env:
            os.environ[ENV_VAR] = args.env
        from common.logger import logger
        if not os.path.isdir(args.results_dir):
            print(f"找不到 {args.results_dir}，无法发送通知")
            sys.exit(1)
        try:
            send_notification(args.results_dir, None)
        except Exception as e:
            logger.error(f"通知发送失败: {e}")
            sys.exit(1)
        print("通知发送完成")
        return

    if args.env:
        os.environ[ENV_VAR] = args.env

    from common.logger import logger
    from common.env_manager import config
    from common.notifier import parse_allure_results

    results_dir = args.results_dir
    report_dir = args.report_dir

    print("=" * 78)
    print(f"  API 自动化测试  |  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  {config.describe()}")
    print(f"  用例目录: {args.file}")
    print(f"  Schema校验: {'开启' if args.api_schema else '关闭'}")
    print("=" * 78)

    if args.clean:
        print("执行前清理：")
        clean_artifacts(results_dir, report_dir)

    cmd = build_pytest_cmd(args, extra_args)
    print(f"\n>>> 开始执行: {' '.join(cmd[2:])}\n")
    exit_code = subprocess.call(cmd, cwd=ROOT_DIR)

    result = parse_allure_results(results_dir)
    print("\n" + "=" * 78)
    print(f"  执行汇总  |  环境 {config.current_env.upper()}")
    print(f"  总数: {result.total}  通过: {result.passed}  失败: {result.failed}  "
          f"异常: {result.error}  跳过: {result.skipped}  通过率: {result.pass_rate}%")
    print("=" * 78)

    report_path = None
    if not args.no_report:
        report_path = generate_report(results_dir, report_dir)
        if report_path:
            print(f"  静态报告已生成: {report_path}")

    if args.notify:
        print("\n发送通知...")
        try:
            send_notification(results_dir, report_path)
        except Exception as e:
            logger.error(f"通知发送失败: {e}")

    if exit_code == 0 and result.is_success():
        print("\n全部 API 用例通过")
    else:
        print(f"\n存在失败用例（pytest 退出码 {exit_code}）")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()