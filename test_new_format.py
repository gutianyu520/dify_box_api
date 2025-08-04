#!/usr/bin/env python3
"""
测试新格式输出的脚本
"""

import asyncio
from app.services.llm_service import LLMService
from app.tags import get_all_tags_formatted

async def test_new_format():
    """测试新的输出格式"""
    
    # 示例会议内容
    agenda_content = """
    花王川崎工場 高濃度原水槽増設工事
    
    議題：
    1. NET作成の進捗確認
    2. 設計数量の確認
    3. 盛土工事の施工条件
    4. 業者見積の査定
    """
    
    recording_content = """
    会議開始
    
    まず、NET作成について説明します。現在、基本設計に基づいてNET作成を進めています。
    
    設計数量について、図面と積算で相違がありました。特に杭工事の部分で、
    設計図では50本となっていますが、実際の施工では55本必要となります。
    
    盛土工事については、現場の状況を考慮して、当初予定より10%増の数量が必要です。
    これは地盤の状態が想定より軟弱だったためです。
    
    業者見積について、A社から提出された見積を査定しました。
    単価が市場価格より15%高いため、再交渉が必要です。
    """
    
    # LLMサービスの初期化
    llm_service = LLMService()
    
    if not llm_service.get_available_providers():
        print("エラー: LLMプロバイダーが設定されていません")
        print("環境変数にGEMINI_API_KEYまたはOPENAI_API_KEYを設定してください")
        return
    
    print("使用可能なプロバイダー:", llm_service.get_available_providers())
    print("\nテスト開始...\n")
    
    try:
        # タグ定義を取得
        tags_definition = get_all_tags_formatted()
        
        # LLMで分析
        response = await llm_service.analyze_with_tags(
            agenda_content=agenda_content,
            recording_content=recording_content,
            tags_definition=tags_definition
        )
        
        print("=== LLM応答 ===")
        print(response)
        print("\n" + "="*50 + "\n")
        
        # 応答をパースして表示
        import json
        import re
        
        # JSON部分を抽出
        json_match = re.search(r'\[[\s\S]*\]', response)
        if json_match:
            parsed_data = json.loads(json_match.group())
            
            print("=== パース結果 ===")
            for category in parsed_data:
                print(f"\n【{category['title']}】")
                print(f"タグリスト: {category.get('tagList', 'N/A')}")
                print("-" * 40)
                print(category['content'])
                
    except Exception as e:
        print(f"エラー: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_new_format())