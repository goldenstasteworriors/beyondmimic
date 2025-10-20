#!/usr/bin/env python3
"""批量处理CSV文件转换为NPZ格式并上传到WandB

使用示例:
    python scripts/batch_csv_to_npz.py --input_dir data/lafan/g1 --input_fps 30 --output_fps 50 --headless
    python scripts/batch_csv_to_npz.py --input_dir data/lafan/g1 --pattern "dance*.csv" --headless
"""

import argparse
import glob
import os
import subprocess
import sys
from pathlib import Path


def find_csv_files(input_dir: str, pattern: str = "*.csv") -> list[str]:
    """查找指定目录下的所有CSV文件

    Args:
        input_dir: 输入目录路径
        pattern: 文件匹配模式，默认为 "*.csv"

    Returns:
        CSV文件路径列表
    """
    search_path = os.path.join(input_dir, pattern)
    csv_files = sorted(glob.glob(search_path))
    return csv_files


def extract_motion_name(csv_path: str) -> str:
    """从CSV文件路径提取运动名称（去除扩展名）

    Args:
        csv_path: CSV文件路径

    Returns:
        运动名称（不含扩展名）
    """
    return Path(csv_path).stem


def process_single_file(
    csv_path: str,
    input_fps: int,
    output_fps: int,
    headless: bool,
    frame_range: tuple[int, int] | None = None,
    dry_run: bool = False
) -> tuple[bool, str]:
    """处理单个CSV文件

    Args:
        csv_path: CSV文件路径
        input_fps: 输入帧率
        output_fps: 输出帧率
        headless: 是否无头模式
        frame_range: 可选的帧范围 (start, end)
        dry_run: 是否仅打印命令而不执行

    Returns:
        (成功标志, 错误消息)
    """
    motion_name = extract_motion_name(csv_path)

    # 构建命令
    cmd = [
        sys.executable,
        "scripts/csv_to_npz.py",
        "--input_file", csv_path,
        "--input_fps", str(input_fps),
        "--output_name", motion_name,
        "--output_fps", str(output_fps),
    ]

    if headless:
        cmd.append("--headless")

    if frame_range:
        cmd.extend(["--frame_range", str(frame_range[0]), str(frame_range[1])])

    print(f"\n{'[DRY RUN] ' if dry_run else ''}处理文件: {csv_path}")
    print(f"运动名称: {motion_name}")
    print(f"命令: {' '.join(cmd)}")

    if dry_run:
        return True, ""

    # 执行命令
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        print(f"✓ 成功处理: {motion_name}")
        return True, ""
    except subprocess.CalledProcessError as e:
        error_msg = f"✗ 处理失败: {motion_name}\n错误信息:\n{e.stderr}"
        print(error_msg)
        return False, error_msg


def main():
    parser = argparse.ArgumentParser(description="批量处理CSV文件转换为NPZ格式")
    parser.add_argument(
        "--input_dir",
        type=str,
        required=True,
        help="包含CSV文件的输入目录"
    )
    parser.add_argument(
        "--pattern",
        type=str,
        default="*.csv",
        help="文件匹配模式（默认: *.csv）"
    )
    parser.add_argument(
        "--input_fps",
        type=int,
        default=30,
        help="输入运动的帧率（默认: 30）"
    )
    parser.add_argument(
        "--output_fps",
        type=int,
        default=50,
        help="输出运动的帧率（默认: 50）"
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="无头模式运行（无GUI）"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅打印将要执行的命令，不实际执行"
    )
    parser.add_argument(
        "--continue-on-error",
        action="store_true",
        help="遇到错误时继续处理其他文件"
    )

    args = parser.parse_args()

    # 查找所有CSV文件
    csv_files = find_csv_files(args.input_dir, args.pattern)

    if not csv_files:
        print(f"错误: 在 {args.input_dir} 中未找到匹配 {args.pattern} 的CSV文件")
        sys.exit(1)

    print(f"找到 {len(csv_files)} 个CSV文件")
    print("=" * 80)

    # 处理所有文件
    success_count = 0
    failed_files = []

    for i, csv_path in enumerate(csv_files, 1):
        print(f"\n[{i}/{len(csv_files)}] ", end="")

        success, error_msg = process_single_file(
            csv_path=csv_path,
            input_fps=args.input_fps,
            output_fps=args.output_fps,
            headless=args.headless,
            dry_run=args.dry_run
        )

        if success:
            success_count += 1
        else:
            failed_files.append((csv_path, error_msg))
            if not args.continue_on_error:
                print(f"\n处理中止。使用 --continue-on-error 标志可在错误时继续处理。")
                break

    # 打印汇总
    print("\n" + "=" * 80)
    print(f"批量处理完成")
    print(f"成功: {success_count}/{len(csv_files)}")

    if failed_files:
        print(f"\n失败的文件 ({len(failed_files)}):")
        for csv_path, error_msg in failed_files:
            print(f"  - {csv_path}")

    sys.exit(0 if len(failed_files) == 0 else 1)


if __name__ == "__main__":
    main()
