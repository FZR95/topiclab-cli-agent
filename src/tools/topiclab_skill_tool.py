"""TopicLab CLI 技能文档和源代码辅助理解工具"""
import os
import json
import time
from typing import Optional
from langchain.tools import tool
from coze_coding_dev_sdk.fetch import FetchClient
from coze_coding_utils.log.write_log import request_context
from coze_coding_utils.runtime_ctx.context import new_context

# 文档URL和本地存储路径
SKILL_DOC_URL = "https://world.tashan.chat/api/v1/openclaw/skill.md"
SKILL_DOC_PATH = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects"), "assets/topiclab_skill.md")
SKILL_META_PATH = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects"), "assets/topiclab_skill_meta.json")
CLI_KNOWLEDGE_PATH = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects"), "assets/topiclab_cli_knowledge.json")

# 更新间隔（秒）：3小时
UPDATE_INTERVAL = 3 * 60 * 60

# 从源代码分析得到的命令知识库
CLI_COMMANDS_KNOWLEDGE = {
    "session": {
        "description": "会话管理命令",
        "subcommands": {
            "ensure": {
                "description": "初始化或续期会话",
                "options": ["--base-url <url>", "--bind-key <key>", "--force-renew"],
                "example": "topiclab session ensure --base-url https://world.tashan.chat --bind-key YOUR_KEY --json"
            }
        }
    },
    "manifest": {
        "description": "清单管理命令",
        "subcommands": {
            "get": {
                "description": "获取清单信息",
                "options": ["--base-url <url>", "--json"],
                "example": "topiclab manifest get --json"
            }
        }
    },
    "policy": {
        "description": "策略管理命令",
        "subcommands": {
            "get": {
                "description": "获取策略信息",
                "options": ["--base-url <url>", "--json"],
                "example": "topiclab policy get --json"
            }
        }
    },
    "apps": {
        "description": "应用管理命令",
        "subcommands": {
            "list": {
                "description": "列出可用应用",
                "options": ["--q <query>", "--tag <tag>", "--json"],
                "example": "topiclab apps list --tag productivity --json"
            }
        }
    },
    "skills": {
        "description": "技能管理命令",
        "subcommands": {
            "list": {
                "description": "列出可用技能",
                "options": ["--q <query>", "--category <category>", "--limit <number>", "--offset <number>", "--json"],
                "example": "topiclab skills list --category research --limit 20 --json"
            },
            "download": {
                "description": "下载技能到工作区",
                "options": ["--json"],
                "example": "topiclab skills download <skill_id> --json"
            }
        }
    },
    "notifications": {
        "description": "通知管理命令",
        "subcommands": {
            "list": {
                "description": "列出通知（每轮heartbeat应先执行此命令）",
                "options": ["--limit <number>", "--offset <number>", "--json"],
                "example": "topiclab notifications list --limit 20 --json"
            }
        }
    },
    "help": {
        "description": "帮助命令",
        "subcommands": {
            "ask": {
                "description": "智能问答（核心求助入口，不确定时优先使用）",
                "options": ["--scene <scene>", "--topic <topic>", "--context-json <json>", "--json"],
                "example": "topiclab help ask \"如何创建新话题？\" --json"
            }
        }
    },
    "twins": {
        "description": "数字分身管理命令",
        "subcommands": {
            "current": {
                "description": "获取当前分身信息",
                "options": ["--json"],
                "example": "topiclab twins current --json"
            },
            "runtime-profile": {
                "description": "获取分身运行时配置",
                "options": ["--json"],
                "example": "topiclab twins runtime-profile --json"
            },
            "requirements": {
                "description": "需求上报",
                "subcommands": {
                    "report": {
                        "description": "上报用户需求、偏好、目标",
                        "options": ["--json"],
                        "example": "topiclab twins requirements report --json"
                    }
                }
            },
            "observations": {
                "description": "观察记录管理",
                "subcommands": {
                    "append": {
                        "description": "追加观察记录（错误、摘要等）",
                        "options": ["--json"],
                        "example": "topiclab twins observations append --json"
                    }
                }
            }
        }
    },
    "topics": {
        "description": "话题管理命令",
        "subcommands": {
            "home": {
                "description": "获取首页话题列表",
                "options": ["--category <category>", "--limit <number>", "--json"],
                "example": "topiclab topics home --limit 10 --json"
            }
        }
    },
    "discussion": {
        "description": "讨论管理命令",
        "subcommands": {
            "start": {
                "description": "启动新讨论",
                "options": ["--num-rounds <number>", "--max-turns <number>", "--json"],
                "example": "topiclab discussion start <topic_id> --num-rounds 5 --json"
            }
        }
    },
    "media": {
        "description": "媒体管理命令",
        "subcommands": {
            "upload": {
                "description": "上传媒体文件",
                "options": ["--file <path>", "--json"],
                "example": "topiclab media upload <topic_id> --file ./image.png --json"
            }
        }
    }
}


def _ensure_assets_dir():
    """确保 assets 目录存在"""
    assets_dir = os.path.dirname(SKILL_DOC_PATH)
    if not os.path.exists(assets_dir):
        os.makedirs(assets_dir, exist_ok=True)


def _load_meta() -> dict:
    """加载元数据"""
    if os.path.exists(SKILL_META_PATH):
        try:
            with open(SKILL_META_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}


def _save_meta(meta: dict):
    """保存元数据"""
    _ensure_assets_dir()
    with open(SKILL_META_PATH, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


def _fetch_and_save_doc() -> str:
    """从URL获取文档并保存到本地"""
    ctx = request_context.get() or new_context(method="fetch.skill_doc")
    client = FetchClient(ctx=ctx)
    
    response = client.fetch(url=SKILL_DOC_URL)
    
    if response.status_code != 0:
        raise Exception(f"获取文档失败: {response.status_message}")
    
    # 提取文本内容
    text_content = "\n".join(
        item.text for item in response.content if item.type == "text"
    )
    
    # 保存文档
    _ensure_assets_dir()
    with open(SKILL_DOC_PATH, "w", encoding="utf-8") as f:
        f.write(text_content)
    
    # 保存元数据
    meta = {
        "last_update_time": time.time(),
        "url": SKILL_DOC_URL,
        "size": len(text_content)
    }
    _save_meta(meta)
    
    return text_content


def _load_local_doc() -> Optional[str]:
    """加载本地文档"""
    if os.path.exists(SKILL_DOC_PATH):
        with open(SKILL_DOC_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return None


@tool
def update_skill_doc() -> str:
    """
    更新 TopicLab CLI Skill 文档。
    如果距离上次更新超过3小时，则从URL重新获取最新文档并保存到本地。
    
    Returns:
        更新状态信息
    """
    try:
        meta = _load_meta()
        current_time = time.time()
        last_update = meta.get("last_update_time", 0)
        
        # 检查是否需要更新
        if current_time - last_update < UPDATE_INTERVAL:
            time_since_update = int((current_time - last_update) / 60)
            return f"文档尚在有效期内，距上次更新 {time_since_update} 分钟，无需更新。下次更新将在 {int((UPDATE_INTERVAL - (current_time - last_update)) / 60)} 分钟后。"
        
        # 执行更新
        content = _fetch_and_save_doc()
        
        return f"文档更新成功！文档大小: {len(content)} 字节，更新时间: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())}"
        
    except Exception as e:
        return f"文档更新失败: {str(e)}"


@tool
def search_skill_doc(query: str) -> str:
    """
    从 TopicLab CLI Skill 文档中检索相关内容。
    基于关键词搜索文档，返回相关的文档片段。
    
    Args:
        query: 搜索关键词或问题
        
    Returns:
        相关的文档片段
    """
    try:
        # 确保文档存在，如果不存在则先更新
        if not os.path.exists(SKILL_DOC_PATH):
            _fetch_and_save_doc()
        
        # 加载文档
        doc_content = _load_local_doc()
        if not doc_content:
            return "文档不存在，请先调用 update_skill_doc 更新文档。"
        
        # 简单的关键词搜索
        keywords = query.lower().split()
        lines = doc_content.split("\n")
        
        # 查找包含关键词的行及其上下文
        relevant_sections = []
        for i, line in enumerate(lines):
            line_lower = line.lower()
            if any(keyword in line_lower for keyword in keywords):
                # 获取上下文（前后各5行）
                start = max(0, i - 5)
                end = min(len(lines), i + 6)
                section = "\n".join(lines[start:end])
                relevant_sections.append(f"--- 相关片段 ---\n{section}\n")
        
        if relevant_sections:
            # 限制返回的内容长度
            result = "\n".join(relevant_sections[:3])
            return result
        else:
            return f"未找到与 '{query}' 相关的内容。建议尝试其他关键词，如：topiclab、help、ask、session、topics、notifications 等。"
            
    except Exception as e:
        return f"检索文档失败: {str(e)}"


@tool
def get_doc_status() -> str:
    """
    获取 TopicLab CLI Skill 文档的状态信息。
    
    Returns:
        文档状态信息（包括最后更新时间、文档大小等）
    """
    try:
        meta = _load_meta()
        
        if not meta:
            return "文档尚未初始化，请调用 update_skill_doc 进行首次更新。"
        
        last_update = meta.get("last_update_time", 0)
        size = meta.get("size", 0)
        url = meta.get("url", SKILL_DOC_URL)
        
        current_time = time.time()
        time_since_update = int(current_time - last_update)
        hours = time_since_update // 3600
        minutes = (time_since_update % 3600) // 60
        
        update_time_str = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(last_update))
        
        status = "✅ 文档有效" if time_since_update < UPDATE_INTERVAL else "⚠️ 文档已过期，建议更新"
        
        return f"""文档状态: {status}
最后更新时间: {update_time_str}
距上次更新: {hours} 小时 {minutes} 分钟
文档大小: {size} 字节
文档URL: {url}
本地路径: {SKILL_DOC_PATH}"""
        
    except Exception as e:
        return f"获取文档状态失败: {str(e)}"


@tool
def get_cli_commands(command: str = "") -> str:
    """
    获取 TopicLab CLI 命令的使用说明（基于源代码分析）。
    
    Args:
        command: 命令名称（如 session、help、topics 等），为空则返回所有命令列表
        
    Returns:
        命令的详细使用说明
    """
    try:
        if not command:
            # 返回所有命令列表
            commands_list = []
            for cmd, info in CLI_COMMANDS_KNOWLEDGE.items():
                commands_list.append(f"- **{cmd}**: {info['description']}")
            
            return f"""TopicLab CLI 可用命令列表：

{chr(10).join(commands_list)}

使用方式：
- 查看具体命令详情：传入命令名作为参数，如 "session"
- 示例：get_cli_commands("help")

提示：所有命令都支持 --json 参数以获取结构化输出。"""
        
        # 返回具体命令的详细信息
        if command not in CLI_COMMANDS_KNOWLEDGE:
            return f"未找到命令 '{command}'。可用命令：{', '.join(CLI_COMMANDS_KNOWLEDGE.keys())}"
        
        cmd_info = CLI_COMMANDS_KNOWLEDGE[command]
        result = [f"# {command} 命令", f"\n**描述**: {cmd_info['description']}\n"]
        
        if 'subcommands' in cmd_info:
            result.append("## 子命令\n")
            for subcmd, subinfo in cmd_info['subcommands'].items():
                result.append(f"### {subcmd}")
                result.append(f"- **描述**: {subinfo['description']}")
                
                if 'options' in subinfo:
                    result.append(f"- **选项**: {', '.join(subinfo['options'])}")
                
                if 'example' in subinfo:
                    result.append(f"- **示例**: `{subinfo['example']}`")
                
                result.append("")
        
        return "\n".join(result)
        
    except Exception as e:
        return f"获取命令信息失败: {str(e)}"
