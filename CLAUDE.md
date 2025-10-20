# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

BeyondMimic是一个通用的人形机器人控制框架，提供高动态的运动跟踪能力。本仓库专注于BeyondMimic中的运动跟踪训练部分，可以训练LAFAN1数据集中的任何sim-to-real运动，无需调整参数。

**技术栈:**
- Isaac Lab v2.1.0 (基于Isaac Sim 4.5.0)
- Python 3.10
- PyTorch
- WandB (用于实验跟踪和运动注册)
- RSL-RL (强化学习库)

**推荐conda环境名:** `whole_body_tracking` 或与项目相关的名称

## 环境设置

### 安装依赖

```bash
# 安装whole_body_tracking包
python -m pip install -e source/whole_body_tracking

# 下载机器人描述文件
curl -L -o unitree_description.tar.gz https://storage.googleapis.com/qiayuanl_robot_descriptions/unitree_description.tar.gz && \
tar -xzf unitree_description.tar.gz -C source/whole_body_tracking/whole_body_tracking/assets/ && \
rm unitree_description.tar.gz
```

### WandB配置

**重要:** 必须设置环境变量 `WANDB_ENTITY` 为您的组织名称（不是个人用户名）:
```bash
export WANDB_ENTITY=your-organization
```

## 常用命令

### 运动数据预处理

将CSV格式的重定向运动转换为包含最大坐标信息的NPZ格式：

```bash
python scripts/csv_to_npz.py --input_file {motion_name}.csv --input_fps 30 --output_name {motion_name} --headless
```

这会自动将处理后的运动文件上传到WandB注册表。

**参数说明:**
- `--input_file`: 输入的CSV文件路径
- `--input_fps`: 输入运动的帧率（默认30）
- `--frame_range START END`: 可选，指定帧范围（从1开始）
- `--output_name`: 输出的运动名称（用于WandB注册表）
- `--output_fps`: 输出运动的帧率（默认50）
- `--headless`: 无GUI模式

**调试提示:**
- 如果 `/tmp` 文件夹不可访问，需要修改 `csv_to_npz.py` L319 & L326 为其他临时文件夹路径

### 回放运动

测试WandB注册表中的运动是否正常：

```bash
python scripts/replay_npz.py --registry_name={your-organization}-org/wandb-registry-motions/{motion_name}
```

### 训练策略

```bash
python scripts/rsl_rl/train.py --task=Tracking-Flat-G1-v0 \
--registry_name {your-organization}-org/wandb-registry-motions/{motion_name} \
--headless --logger wandb --log_project_name {project_name} --run_name {run_name}
```

**常用参数:**
- `--task`: 任务名称（例如 `Tracking-Flat-G1-v0`）
- `--registry_name`: WandB注册表中的运动名称
- `--num_envs`: 并行环境数量
- `--seed`: 随机种子
- `--max_iterations`: 最大训练迭代次数
- `--headless`: 无GUI模式
- `--logger wandb`: 使用WandB记录日志
- `--log_project_name`: WandB项目名称
- `--run_name`: 运行名称
- `--video`: 录制训练视频
- `--video_length`: 视频长度（步数）
- `--video_interval`: 视频录制间隔（步数）

### 评估策略

```bash
python scripts/rsl_rl/play.py --task=Tracking-Flat-G1-v0 --num_envs=2 --wandb_path={wandb-run-path}
```

**注意:** WandB运行路径格式为 `{your_organization}/{project_name}/{8-character-id}`，可在运行概览页面找到。`run_name` 和 `run_path` 是不同的。

## 代码架构

### 核心MDP定义 (`source/whole_body_tracking/whole_body_tracking/tasks/tracking/mdp/`)

这个目录包含定义BeyondMimic MDP的原子函数：

- **`commands.py`**: 命令库，用于从参考运动、当前机器人状态计算相关变量和误差。包括姿态和速度误差计算、初始状态随机化、自适应采样等。

- **`rewards.py`**: 实现DeepMimic奖励函数和平滑项。

- **`events.py`**: 实现域随机化项。

- **`observations.py`**: 实现运动跟踪和数据收集的观察项。

- **`terminations.py`**: 实现早期终止和超时逻辑。

### 配置文件

- **`source/whole_body_tracking/whole_body_tracking/tasks/tracking/tracking_env_cfg.py`**:
  包含跟踪任务的环境（MDP）超参数配置。

- **`source/whole_body_tracking/whole_body_tracking/tasks/tracking/config/g1/agents/rsl_rl_ppo_cfg.py`**:
  包含跟踪任务的PPO超参数配置。

- **`source/whole_body_tracking/whole_body_tracking/tasks/tracking/config/g1/flat_env_cfg.py`**:
  G1机器人在平面地形上的具体环境配置。

### 机器人配置 (`source/whole_body_tracking/whole_body_tracking/robots/`)

包含机器人特定设置：
- 电枢参数
- 关节刚度/阻尼计算
- 动作尺度计算

支持的机器人：
- G1 (`g1.py`)
- SMPL (`smpl.py`)
- 自定义执行器模型 (`actuator.py`)

### 工具脚本 (`scripts/`)

- `csv_to_npz.py`: 预处理运动数据
- `replay_npz.py`: 回放和验证运动
- `upload_npz.py`: 上传运动到WandB
- `rsl_rl/train.py`: 训练RL策略
- `rsl_rl/play.py`: 评估训练好的策略
- `rsl_rl/cli_args.py`: RSL-RL命令行参数定义

## 代码质量工具

### Pre-commit钩子

项目使用pre-commit进行代码质量检查：

```bash
# 安装pre-commit钩子
pre-commit install

# 手动运行所有检查
pre-commit run --all-files
```

包含的检查：
- **black**: 代码格式化（行长120）
- **flake8**: 代码风格检查
- **isort**: import排序
- **pyupgrade**: Python语法升级
- **codespell**: 拼写检查

### 代码格式

- 行长度：120字符
- Python版本：3.10
- 使用black配置文件进行格式化
- import顺序按照isort的black配置

## 数据来源

本项目支持以下运动数据集（需遵循原始许可证）：

- **LAFAN1 Dataset**: Unitree重定向版本可在 [HuggingFace](https://huggingface.co/datasets/lvhaidong/LAFAN1_Retargeting_Dataset) 获取
- **Sidekicks**: 来自 [KungfuBot](https://kungfu-bot.github.io/)
- **庆祝动作**: 来自 [ASAP](https://github.com/LeCAR-Lab/ASAP)
- **平衡动作**: 来自 [HuB](https://hub-robot.github.io/)

**注意:** 参考运动应该已经被重定向并且只使用广义坐标。

## 相关链接

- 网站: https://beyondmimic.github.io/
- 论文: https://arxiv.org/abs/2508.08241
- 视频: https://youtu.be/RS_MtKVIAzY
- Sim-to-real部署: https://github.com/HybridRobotics/motion_tracking_controller
- MuJoCo替代实现: https://github.com/mujocolab/mjlab
