#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
钉钉真实股票分析机器人
集成真实数据源的股票分析功能
"""

import os
import re
import json
import logging
from flask import Flask, request, jsonify
from datetime import datetime
from 真实股票分析机器人 import RealStockAnalyzer

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

class DingTalkRealStockBot:
    """钉钉真实股票分析机器人"""
    
    def __init__(self):
        # 钉钉配置
        self.dingtalk_access_token = os.getenv('DINGTALK_ACCESS_TOKEN', 'fd234735ff91d999f891e33babaa561f27ac27c58dd9c26a5aaecb8dd076cf1d')
        
        # 真实股票分析器
        self.analyzer = RealStockAnalyzer()
        
        logger.info("🤖 钉钉真实股票分析机器人初始化完成")
    
    def parse_stock_code(self, message: str) -> str:
        """从消息中提取股票代码"""
        # 匹配6位数字股票代码
        pattern = r'\b(\d{6})\b'
        matches = re.findall(pattern, message)
        
        if matches:
            return matches[0]
        
        # 匹配股票名称到代码的映射
        name_to_code = {
            '上海贝岭': '600171',
            '贵州茅台': '600519',
            '茅台': '600519',
            '平安银行': '000001',
            '万科': '000002',
            '万科a': '000002',
            '浦发银行': '600000',
            '招商银行': '600036',
            '五粮液': '000858',
            '中国平安': '601318',
            '工商银行': '601398',
            '建设银行': '601939',
            '中国银行': '601988',
            '农业银行': '601288',
            '中国石油': '601857',
            '中国石化': '600028',
            '中国移动': '600941',
            '中国联通': '600050',
            '中国电信': '601728'
        }
        
        message_lower = message.lower()
        for name, code in name_to_code.items():
            if name.lower() in message_lower:
                return code
        
        return None
    
    def is_stock_query(self, message: str) -> bool:
        """判断是否为股票查询"""
        # 股票相关关键词
        stock_keywords = [
            '分析', '查询', '怎么样', '行情', '价格', '涨跌',
            '股票', '股价', '技术', '走势', '趋势', '买卖',
            '投资', '建议', '评级', '风险'
        ]
        
        # 包含6位数字或股票关键词
        has_code = bool(re.search(r'\b\d{6}\b', message))
        has_keyword = any(keyword in message for keyword in stock_keywords)
        
        return has_code or has_keyword
    
    def format_analysis_for_dingtalk(self, analysis: str) -> str:
        """格式化分析结果为钉钉消息"""
        if not analysis or analysis.startswith('❌'):
            return analysis
        
        # 提取关键信息
        lines = analysis.split('\n')
        key_info = []
        
        for line in lines:
            # 保留重要信息行
            if any(keyword in line for keyword in [
                '当前价格', '涨跌幅度', '位置判断', '前峰', '前级', 
                '突破目标', '防守底线', '技术形态分析', '交易策略', 
                '风险评估', '综合评级', '分析时间'
            ]):
                key_info.append(line)
        
        # 重新组织格式
        if len(key_info) >= 5:
            # 获取股票名称和代码
            title_match = re.search(r'⛰️ (.+?) \((\d{6})\)', analysis)
            if title_match:
                stock_name, stock_code = title_match.groups()
            else:
                stock_name, stock_code = "股票", "000000"
            
            # 简化版报告
            simplified = f"""📊 **{stock_name} ({stock_code}) 实时分析**

💰 **实时行情**
{next((line for line in key_info if '当前价格' in line), '价格信息获取中...')}
{next((line for line in key_info if '涨跌幅度' in line), '涨跌信息获取中...')}

⛰️ **峰级分析**
{next((line for line in key_info if '位置判断' in line), '位置分析中...')}
{next((line for line in key_info if '前峰' in line), '前峰计算中...')}
{next((line for line in key_info if '前级' in line), '前级计算中...')}
{next((line for line in key_info if '突破目标' in line), '目标计算中...')}
{next((line for line in key_info if '防守底线' in line), '支撑计算中...')}

📈 **技术分析**
{next((line for line in lines if '技术形态分析' in line), '')}
{next((line for line in lines if line.startswith('🔴') or line.startswith('🟢') or line.startswith('📊')), '形态分析中...')}

🎯 **投资建议**
{next((line for line in key_info if '交易策略' in line), '策略分析中...')}
{next((line for line in lines if '🟢' in line and ('买入' in line or '关注' in line or '观望' in line)), '建议生成中...')}

⚠️ **风险提示**
{next((line for line in key_info if '风险评估' in line), '风险评估中...')}

{next((line for line in key_info if '综合评级' in line), '⭐⭐⭐ 评级计算中')}

🔥 真实数据 | {datetime.now().strftime('%H:%M')} 更新"""
            
            return simplified
        
        # 如果解析失败，返回原始分析（截取前1000字符）
        return analysis[:1000] + "..." if len(analysis) > 1000 else analysis
    
    def handle_stock_query(self, message: str) -> str:
        """处理股票查询"""
        try:
            # 提取股票代码
            stock_code = self.parse_stock_code(message)
            
            if not stock_code:
                return """❓ **未识别到股票代码**

💡 **使用方法：**
• 发送6位股票代码，如：600171
• 发送股票名称，如：上海贝岭分析
• 发送：茅台怎么样

📋 **支持的股票：**
• 上海贝岭 (600171)
• 贵州茅台 (600519)
• 平安银行 (000001)
• 万科A (000002)
• 五粮液 (000858)
等主流股票"""
            
            logger.info(f"开始分析股票: {stock_code}")
            
            # 调用真实分析
            analysis = self.analyzer.analyze_stock(stock_code)
            
            if analysis.startswith('❌'):
                return f"""❌ **数据获取失败**

股票代码：{stock_code}
原因：{analysis}

💡 **建议：**
• 检查股票代码是否正确
• 稍后重试
• 或尝试其他股票"""
            
            # 格式化为钉钉消息
            formatted = self.format_analysis_for_dingtalk(analysis)
            return formatted
            
        except Exception as e:
            logger.error(f"股票查询处理失败: {e}")
            return f"❌ **分析过程出错**\n\n错误信息：{str(e)}\n\n请稍后重试或联系技术支持"
    
    def handle_help_query(self) -> str:
        """处理帮助查询"""
        return """🤖 **真实股票分析助手**

📈 **功能特色：**
• 真实数据源（腾讯财经、新浪财经、东方财富）
• 峰级分析算法（前峰、前级、突破目标）
• 技术形态识别
• 风险评估
• 投资建议

💡 **使用方法：**
• 直接发送股票代码：600171
• 发送股票名称：上海贝岭分析
• 询问股票：茅台怎么样？

📊 **分析内容：**
• 实时价格和涨跌幅
• 峰级技术分析
• K线形态识别
• 成交量分析
• 交易策略建议
• 风险评估等级

⚠️ **免责声明：**
分析结果仅供参考，投资有风险，入市需谨慎

🔥 基于真实数据 | 专业技术分析"""
    
    def process_message(self, message: str) -> str:
        """处理消息"""
        try:
            message = message.strip()
            
            # 帮助查询
            if any(word in message.lower() for word in ['帮助', 'help', '功能', '怎么用', '使用方法']):
                return self.handle_help_query()
            
            # 股票查询
            if self.is_stock_query(message):
                return self.handle_stock_query(message)
            
            # 默认响应
            return """🤖 **股票分析助手**

💡 我可以帮您：
• 📊 分析股票：发送股票代码或名称
• 📈 技术分析：K线、峰级、趋势分析
• 🎯 投资建议：基于真实数据的专业建议

**示例：**
• 600171
• 上海贝岭分析
• 茅台怎么样

发送"帮助"查看详细功能"""
            
        except Exception as e:
            logger.error(f"消息处理失败: {e}")
            return "❌ 消息处理出错，请稍后重试"

# 创建机器人实例
bot = DingTalkRealStockBot()

@app.route('/webhook', methods=['POST'])
def webhook():
    """钉钉回调处理"""
    try:
        data = request.get_json()
        logger.info(f"收到钉钉回调: {data}")
        
        # 解析消息
        if 'text' in data and 'content' in data['text']:
            message = data['text']['content']
            user_id = data.get('senderNick', 'unknown')
            
            logger.info(f"用户 {user_id} 发送消息: {message}")
            
            # 处理消息
            response_text = bot.process_message(message)
            
            # 返回响应
            return jsonify({
                "msgtype": "text",
                "text": {
                    "content": response_text
                }
            })
        
        return jsonify({"msg": "ok"})
        
    except Exception as e:
        logger.error(f"Webhook处理失败: {e}")
        return jsonify({"error": "处理失败"}), 500

@app.route('/health', methods=['GET'])
def health():
    """健康检查"""
    return jsonify({
        "status": "ok", 
        "timestamp": datetime.now().isoformat(),
        "service": "钉钉真实股票分析机器人"
    })

@app.route('/test/<stock_code>', methods=['GET'])
def test_analysis(stock_code):
    """测试分析功能"""
    try:
        result = bot.handle_stock_query(stock_code)
        return jsonify({"stock_code": stock_code, "analysis": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/', methods=['GET'])
def home():
    """首页"""
    return """
    <h1>🤖 钉钉真实股票分析机器人</h1>
    <p>✅ 服务运行正常</p>
    <p>🔗 Webhook: /webhook</p>
    <p>💊 健康检查: /health</p>
    <p>🧪 测试分析: /test/600171</p>
    <p>🔥 基于真实数据源</p>
    <p>📊 支持峰级技术分析</p>
    """

if __name__ == '__main__':
    print("🚀 钉钉真实股票分析机器人启动")
    print("📊 特色功能:")
    print("   • 真实数据源（腾讯财经、新浪财经、东方财富）")
    print("   • 峰级分析算法")
    print("   • 技术形态识别")
    print("   • 风险评估")
    print("   • 投资建议")
    print("")
    print("💡 测试方法:")
    print("   curl -X POST http://localhost:8080/webhook \\")
    print("     -H 'Content-Type: application/json' \\")
    print("     -d '{\"text\":{\"content\":\"600171\"}}'")
    print("")
    
    # 启动Flask服务
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=False)
