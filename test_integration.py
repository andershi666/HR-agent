#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试 LobeChat 与 CrewAI 的集成
运行此脚本验证两层是否正确连接
"""

import sys
import json
import requests
from pathlib import Path

# 添加路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT / "agent-core"))
sys.path.insert(0, str(PROJECT_ROOT / "gateway"))


def test_gateway_health():
    """测试 Gateway 健康状态"""
    print("\n📡 测试 Gateway 健康状态...")
    try:
        resp = requests.get("http://localhost:8080/health", timeout=5)
        if resp.status_code == 200:
            print(f"   ✅ Gateway 正常运行: {resp.json()}")
            return True
        else:
            print(f"   ❌ Gateway 返回错误: {resp.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("   ❌ Gateway 未启动，请先运行 start_gateway.sh")
        return False
    except Exception as e:
        print(f"   ❌ 请求失败: {e}")
        return False


def test_models_list():
    """测试模型列表接口"""
    print("\n📋 测试模型列表...")
    try:
        resp = requests.get("http://localhost:8080/v1/models", timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            models = data.get("data", [])
            print(f"   ✅ 可用模型: {len(models)} 个")
            for m in models[:5]:
                print(f"      - {m['id']}")
            if len(models) > 5:
                print(f"      ... 还有 {len(models) - 5} 个")
            return True
        else:
            print(f"   ❌ 模型列表获取失败: {resp.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ 请求失败: {e}")
        return False


def test_chat_completion():
    """测试对话接口"""
    print("\n💬 测试对话接口 (流式)...")
    try:
        payload = {
            "model": "hr-agent",
            "messages": [
                {"role": "user", "content": "你好，请介绍一下你自己"}
            ],
            "stream": True
        }
        resp = requests.post(
            "http://localhost:8080/v1/chat/completions",
            json=payload,
            stream=True,
            timeout=30
        )
        
        if resp.status_code == 200:
            print("   ✅ 对话接口正常")
            
            # 读取流式响应
            content_parts = []
            for line in resp.iter_lines():
                if line:
                    line = line.decode('utf-8')
                    if line.startswith('data: '):
                        data = line[6:]
                        if data == '[DONE]':
                            break
                        try:
                            chunk = json.loads(data)
                            delta = chunk.get('choices', [{}])[0].get('delta', {})
                            if 'content' in delta:
                                content_parts.append(delta['content'])
                        except:
                            pass
            
            response_text = ''.join(content_parts)
            if response_text:
                print(f"   📝 AI 回复 (前100字): {response_text[:100]}...")
            return True
        else:
            print(f"   ❌ 对话接口失败: {resp.status_code}")
            print(f"   响应: {resp.text[:200]}")
            return False
    except Exception as e:
        print(f"   ❌ 请求失败: {e}")
        return False


def test_agent_core_direct():
    """直接测试 Agent Core"""
    print("\n🤖 测试 Agent Core (直接调用)...")
    try:
        from agent_core.main import get_agent_core
        
        agent_core = get_agent_core()
        health = agent_core.health_check()
        print(f"   ✅ Agent Core 正常运行")
        print(f"      - 智能体数量: {health['agents_count']}")
        print(f"      - 工具数量: {health['tools_count']}")
        print(f"      - LLM Provider: {health['llm_provider']}")
        
        # 列出智能体
        agents = agent_core.list_agents()
        print(f"   📋 智能体列表:")
        for a in agents[:5]:
            print(f"      - {a['name']} ({a['role']})")
        
        return True
    except Exception as e:
        print(f"   ❌ Agent Core 测试失败: {e}")
        return False


def main():
    print("=" * 50)
    print("   LobeChat + CrewAI 集成测试")
    print("=" * 50)
    
    results = []
    
    # 1. 测试 Agent Core (底层)
    results.append(("Agent Core", test_agent_core_direct()))
    
    # 2. 测试 Gateway (中间层)
    results.append(("Gateway 健康", test_gateway_health()))
    results.append(("模型列表", test_models_list()))
    
    # 3. 测试完整链路
    results.append(("对话接口", test_chat_completion()))
    
    # 总结
    print("\n" + "=" * 50)
    print("   测试结果汇总")
    print("=" * 50)
    
    all_passed = True
    for name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"   {name}: {status}")
        if not passed:
            all_passed = False
    
    print("=" * 50)
    
    if all_passed:
        print("\n🎉 所有测试通过！LobeChat 与 CrewAI 已成功集成！")
        print("\n下一步:")
        print("  1. 启动 LobeChat: cd frontend/lobe-chat && pnpm dev")
        print("  2. 在 LobeChat 中配置 OpenAI 代理为: http://localhost:8080/v1")
        print("  3. 开始使用 HR 智能助手！")
    else:
        print("\n⚠️  部分测试失败，请检查配置")
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
