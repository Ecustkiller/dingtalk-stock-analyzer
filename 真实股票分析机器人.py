#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
真实股票分析机器人
支持输入股票代码获取详细技术分析
基于峰级分析方法
"""

import requests
import json
import re
import time
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RealStockAnalyzer:
    """真实股票分析器"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        logger.info("📊 真实股票分析器初始化完成")
    
    def get_stock_realtime_data(self, stock_code: str) -> Optional[Dict]:
        """获取股票实时数据（多数据源备用）"""
        
        # 方法1：新浪财经
        data = self._get_sina_realtime_data(stock_code)
        if data:
            return data
        
        # 方法2：腾讯财经
        data = self._get_qq_realtime_data(stock_code)
        if data:
            return data
        
        # 所有真实数据源都失败
        logger.error(f"所有数据源都无法获取{stock_code}的实时数据")
        return None
    
    def _get_sina_realtime_data(self, stock_code: str) -> Optional[Dict]:
        """新浪财经实时数据"""
        try:
            # 判断市场
            if stock_code.startswith('6'):
                market = 'sh'
            elif stock_code.startswith(('0', '3')):
                market = 'sz'
            else:
                market = 'sh'
            
            url = f"https://hq.sinajs.cn/list={market}{stock_code}"
            response = self.session.get(url, timeout=8)
            
            if response.status_code == 200:
                content = response.text
                if 'var hq_str_' in content and '"' in content:
                    data_str = content.split('"')[1]
                    items = data_str.split(',')
                    
                    if len(items) >= 32 and items[0]:  # 确保有股票名称
                        return {
                            'name': items[0],
                            'open': float(items[1]) if items[1] else 0,
                            'prev_close': float(items[2]) if items[2] else 0,
                            'current': float(items[3]) if items[3] else 0,
                            'high': float(items[4]) if items[4] else 0,
                            'low': float(items[5]) if items[5] else 0,
                            'volume': int(float(items[8])) if items[8] else 0,
                            'amount': float(items[9]) if items[9] else 0,
                            'date': items[30] if len(items) > 30 else '',
                            'time': items[31] if len(items) > 31 else ''
                        }
        except Exception as e:
            logger.warning(f"新浪财经获取{stock_code}数据失败: {e}")
        
        return None
    
    def _get_qq_realtime_data(self, stock_code: str) -> Optional[Dict]:
        """腾讯财经实时数据"""
        try:
            # 判断市场前缀
            if stock_code.startswith('6'):
                symbol = f"sh{stock_code}"
            elif stock_code.startswith(('0', '3')):
                symbol = f"sz{stock_code}"
            else:
                symbol = f"sh{stock_code}"
            
            # 腾讯财经实时API
            url = f"http://qt.gtimg.cn/q={symbol}"
            response = self.session.get(url, timeout=8)
            
            if response.status_code == 200:
                content = response.text
                if '="' in content:
                    data_str = content.split('="')[1].split('"')[0]
                    items = data_str.split('~')
                    
                    if len(items) >= 45 and items[1]:  # 确保有股票名称
                        current = float(items[3]) if items[3] else 0
                        prev_close = float(items[4]) if items[4] else 0
                        open_price = float(items[5]) if items[5] else 0
                        volume = int(float(items[6])) if items[6] else 0
                        
                        return {
                            'name': items[1],
                            'open': open_price,
                            'prev_close': prev_close,
                            'current': current,
                            'high': float(items[33]) if len(items) > 33 and items[33] else current,
                            'low': float(items[34]) if len(items) > 34 and items[34] else current,
                            'volume': volume,
                            'amount': float(items[37]) if len(items) > 37 and items[37] else 0,
                            'date': datetime.now().strftime('%Y-%m-%d'),
                            'time': datetime.now().strftime('%H:%M:%S')
                        }
        except Exception as e:
            logger.warning(f"腾讯财经获取{stock_code}数据失败: {e}")
        
        return None
    
    
    def get_stock_history_data(self, stock_code: str, days: int = 60) -> Optional[pd.DataFrame]:
        """获取股票历史数据（多数据源）"""
        
        # 方法1：腾讯财经历史数据
        df = self._get_qq_history_data(stock_code, days)
        if df is not None and len(df) > 0:
            return df
        
        # 方法2：新浪财经历史数据
        df = self._get_sina_history_data(stock_code, days)
        if df is not None and len(df) > 0:
            return df
        
        # 方法3：东方财富历史数据
        df = self._get_eastmoney_history_data(stock_code, days)
        if df is not None and len(df) > 0:
            return df
        
        logger.error(f"所有数据源都无法获取{stock_code}的历史数据")
        return None
    
    def _get_qq_history_data(self, stock_code: str, days: int) -> Optional[pd.DataFrame]:
        """腾讯财经历史数据"""
        try:
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
            
            # 判断市场前缀
            if stock_code.startswith('6'):
                symbol = f"sh{stock_code}"
            elif stock_code.startswith(('0', '3')):
                symbol = f"sz{stock_code}"
            else:
                symbol = f"sh{stock_code}"
            
            # 腾讯财经历史数据API
            url = f"http://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
            params = {
                'param': f"{symbol},day,{start_date},{end_date},60,qfq",
                '_var': 'kline_dayqfq',
                'r': str(int(time.time()))
            }
            
            response = self.session.get(url, params=params, timeout=15)
            
            if response.status_code == 200:
                content = response.text
                if '=' in content:
                    json_str = content.split('=', 1)[1].strip().rstrip(';')
                    data = json.loads(json_str)
                    
                    if 'data' in data and data['data'] and 'qfqday' in data['data']:
                        klines = data['data']['qfqday']
                        
                        if len(klines) > 0:
                            # 转换为DataFrame
                            df_data = []
                            for kline in klines:
                                if len(kline) >= 6:
                                    df_data.append({
                                        'date': kline[0],
                                        'open': float(kline[1]),
                                        'close': float(kline[2]),
                                        'high': float(kline[3]),
                                        'low': float(kline[4]),
                                        'volume': int(float(kline[5]))
                                    })
                            
                            if df_data:
                                df = pd.DataFrame(df_data)
                                df['date'] = pd.to_datetime(df['date'])
                                df = df.sort_values('date').reset_index(drop=True)
                                logger.info(f"腾讯财经获取{stock_code}历史数据成功，共{len(df)}条")
                                return df
                                
        except Exception as e:
            logger.warning(f"腾讯财经获取{stock_code}历史数据失败: {e}")
        
        return None
    
    def _get_sina_history_data(self, stock_code: str, days: int) -> Optional[pd.DataFrame]:
        """新浪财经历史数据"""
        try:
            # 新浪财经历史数据接口
            if stock_code.startswith('6'):
                symbol = f"sh{stock_code}"
            elif stock_code.startswith(('0', '3')):
                symbol = f"sz{stock_code}"
            else:
                symbol = f"sh{stock_code}"
            
            # 计算日期范围
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            
            # 构建URL
            url = f"http://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData"
            params = {
                'symbol': symbol,
                'scale': '240',  # 日线
                'ma': 'no',
                'datalen': str(days)
            }
            
            response = self.session.get(url, params=params, timeout=15)
            
            if response.status_code == 200:
                content = response.text
                if content and content.strip() and content.startswith('['):
                    data = json.loads(content)
                    
                    if data and len(data) > 0:
                        df_data = []
                        for item in data:
                            if all(key in item for key in ['day', 'open', 'high', 'low', 'close', 'volume']):
                                df_data.append({
                                    'date': item['day'],
                                    'open': float(item['open']),
                                    'high': float(item['high']),
                                    'low': float(item['low']),
                                    'close': float(item['close']),
                                    'volume': int(float(item['volume']))
                                })
                        
                        if df_data:
                            df = pd.DataFrame(df_data)
                            df['date'] = pd.to_datetime(df['date'])
                            df = df.sort_values('date').reset_index(drop=True)
                            logger.info(f"新浪财经获取{stock_code}历史数据成功，共{len(df)}条")
                            return df
                            
        except Exception as e:
            logger.warning(f"新浪财经获取{stock_code}历史数据失败: {e}")
        
        return None
    
    def _get_eastmoney_history_data(self, stock_code: str, days: int) -> Optional[pd.DataFrame]:
        """东方财富历史数据"""
        try:
            # 东方财富数据接口
            if stock_code.startswith('6'):
                secid = f"1.{stock_code}"  # 上海
            elif stock_code.startswith(('0', '3')):
                secid = f"0.{stock_code}"  # 深圳
            else:
                secid = f"1.{stock_code}"
            
            # 计算日期
            end_date = datetime.now().strftime('%Y%m%d')
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y%m%d')
            
            url = "http://push2his.eastmoney.com/api/qt/stock/kline/get"
            params = {
                'secid': secid,
                'ut': 'fa5fd1943c7b386f172d6893dbfba10b',
                'fields1': 'f1,f2,f3,f4,f5,f6',
                'fields2': 'f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61',
                'klt': '101',  # 日线
                'fqt': '1',    # 前复权
                'beg': start_date,
                'end': end_date,
                '_': str(int(time.time() * 1000))
            }
            
            response = self.session.get(url, params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                
                if 'data' in data and data['data'] and 'klines' in data['data']:
                    klines = data['data']['klines']
                    
                    if len(klines) > 0:
                        df_data = []
                        for kline in klines:
                            items = kline.split(',')
                            if len(items) >= 6:
                                df_data.append({
                                    'date': items[0],
                                    'open': float(items[1]),
                                    'close': float(items[2]),
                                    'high': float(items[3]),
                                    'low': float(items[4]),
                                    'volume': int(float(items[5]))
                                })
                        
                        if df_data:
                            df = pd.DataFrame(df_data)
                            df['date'] = pd.to_datetime(df['date'])
                            df = df.sort_values('date').reset_index(drop=True)
                            logger.info(f"东方财富获取{stock_code}历史数据成功，共{len(df)}条")
                            return df
                            
        except Exception as e:
            logger.warning(f"东方财富获取{stock_code}历史数据失败: {e}")
        
        return None
    
    def calculate_peak_level_analysis(self, df: pd.DataFrame) -> Dict[str, Any]:
        """计算峰级分析"""
        if df is None or len(df) < 15:
            return {}
        
        try:
            close_prices = df['close'].values
            high_prices = df['high'].values
            low_prices = df['low'].values
            
            # 计算峰级点（简化版左三右三算法）
            peaks = []  # 峰
            valleys = []  # 谷
            
            for i in range(3, len(close_prices) - 3):
                # 峰：左三右三都比当前点低
                if all(high_prices[i] > high_prices[j] for j in range(i-3, i)) and \
                   all(high_prices[i] > high_prices[j] for j in range(i+1, i+4)):
                    peaks.append((i, high_prices[i]))
                
                # 谷：左三右三都比当前点高
                if all(low_prices[i] < low_prices[j] for j in range(i-3, i)) and \
                   all(low_prices[i] < low_prices[j] for j in range(i+1, i+4)):
                    valleys.append((i, low_prices[i]))
            
            # 获取最近的峰谷
            current_price = close_prices[-1]
            
            # 前峰（最近的高点）
            prev_peak = max(peaks, key=lambda x: x[1]) if peaks else None
            
            # 前级（最近的低点）
            prev_valley = min(valleys, key=lambda x: x[1]) if valleys else None
            
            # 中枢价格（峰谷中点）
            if prev_peak and prev_valley:
                center_price = (prev_peak[1] + prev_valley[1]) / 2
            else:
                center_price = current_price
            
            # 突破目标和防守底线
            if prev_peak:
                breakthrough_target = prev_peak[1] * 1.02  # 前峰+2%
            else:
                breakthrough_target = current_price * 1.05
            
            if prev_valley:
                defense_line = prev_valley[1] * 0.98  # 前级-2%
            else:
                defense_line = current_price * 0.95
            
            # 位置判断
            if current_price > center_price * 1.05:
                position = "高位运行"
            elif current_price < center_price * 0.95:
                position = "低位运行"
            else:
                position = "中位震荡"
            
            # 突破分析
            if prev_peak and prev_valley:
                if current_price > prev_peak[1]:
                    breakthrough_analysis = f"📈 已突破前峰 ¥{prev_peak[1]:.2f}"
                elif current_price < prev_valley[1]:
                    breakthrough_analysis = f"📉 已跌破前级 ¥{prev_valley[1]:.2f}"
                else:
                    breakthrough_analysis = f"📊 在前峰 ¥{prev_peak[1]:.2f} 和前级 ¥{prev_valley[1]:.2f} 之间震荡"
            else:
                breakthrough_analysis = "📊 峰级点数据不足"
            
            return {
                'position': position,
                'prev_peak': prev_peak[1] if prev_peak else current_price,
                'prev_valley': prev_valley[1] if prev_valley else current_price,
                'center_price': center_price,
                'breakthrough_target': breakthrough_target,
                'defense_line': defense_line,
                'breakthrough_analysis': breakthrough_analysis,
                'peak_count': len(peaks),
                'valley_count': len(valleys)
            }
            
        except Exception as e:
            logger.error(f"峰级分析计算失败: {e}")
            return {}
    
    def analyze_candlestick_pattern(self, df: pd.DataFrame) -> Dict[str, str]:
        """分析K线形态"""
        if df is None or len(df) == 0:
            return {'pattern': '数据不足', 'description': '无法分析'}
        
        try:
            last_row = df.iloc[-1]
            open_price = last_row['open']
            close_price = last_row['close']
            high_price = last_row['high']
            low_price = last_row['low']
            
            # 实体大小
            body_size = abs(close_price - open_price)
            total_size = high_price - low_price
            body_ratio = body_size / total_size if total_size > 0 else 0
            
            # 上下影线
            if close_price > open_price:
                # 阳线
                upper_shadow = high_price - close_price
                lower_shadow = open_price - low_price
                color = "阳线"
                trend = "上涨形态"
            else:
                # 阴线
                upper_shadow = high_price - open_price
                lower_shadow = close_price - low_price
                color = "阴线"
                trend = "下跌形态"
            
            # 形态判断
            if body_ratio > 0.7:
                if color == "阳线":
                    pattern = "🟢 大阳线"
                else:
                    pattern = "🔴 大阴线"
            elif body_ratio > 0.3:
                if color == "阳线":
                    pattern = "🟢 普通阳线"
                else:
                    pattern = "🔴 普通阴线"
            else:
                pattern = "📊 十字星"
                trend = "整理形态"
            
            # 影线分析
            shadow_ratio = (upper_shadow + lower_shadow) / total_size if total_size > 0 else 0
            if shadow_ratio > 0.5:
                shadow_desc = "影线较长，变盘信号"
            elif shadow_ratio > 0.3:
                shadow_desc = "影线正常，形态较为标准"
            else:
                shadow_desc = "影线很短，趋势明确"
            
            return {
                'pattern': pattern,
                'description': trend,
                'shadow_analysis': shadow_desc
            }
            
        except Exception as e:
            logger.error(f"K线形态分析失败: {e}")
            return {'pattern': '分析失败', 'description': '技术错误'}
    
    def analyze_volume(self, df: pd.DataFrame, current_volume: int) -> Dict[str, str]:
        """分析成交量"""
        if df is None or len(df) < 5:
            return {'status': '数据不足', 'description': '无法分析'}
        
        try:
            # 计算平均成交量
            avg_volume = df['volume'].tail(10).mean()
            volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1
            
            if volume_ratio > 1.5:
                status = "放量上涨" if df['close'].iloc[-1] > df['close'].iloc[-2] else "放量下跌"
                description = "市场活跃度较高"
            elif volume_ratio > 0.8:
                status = "正常成交"
                description = "市场参与度适中"
            else:
                status = "缩量整理"
                description = "市场观望情绪浓"
            
            return {
                'status': status,
                'description': description,
                'volume_ratio': f"{volume_ratio:.2f}"
            }
            
        except Exception as e:
            logger.error(f"成交量分析失败: {e}")
            return {'status': '分析失败', 'description': '技术错误'}
    
    def generate_trading_strategy(self, peak_analysis: Dict, realtime_data: Dict) -> Dict[str, str]:
        """生成交易策略"""
        try:
            current_price = realtime_data['current']
            position = peak_analysis.get('position', '中位震荡')
            
            # 基于峰级分析的策略
            if position == "低位运行":
                strategy = "🟢 关注买入"
                suggestion = "价格处于相对低位，可考虑分批建仓"
            elif position == "高位运行":
                strategy = "🟡 观望为主"
                suggestion = "价格相对较高，建议等待回调机会"
            else:
                strategy = "🟡 观望为主"
                suggestion = "震荡整理阶段"
            
            # 成交量提示
            volume_hint = "成交量一般，保持谨慎"
            
            return {
                'strategy': strategy,
                'suggestion': suggestion,
                'volume_hint': volume_hint
            }
            
        except Exception as e:
            logger.error(f"交易策略生成失败: {e}")
            return {
                'strategy': '🟡 观望为主',
                'suggestion': '数据分析异常，建议谨慎操作',
                'volume_hint': '请人工验证数据'
            }
    
    def calculate_risk_assessment(self, df: pd.DataFrame, realtime_data: Dict) -> Dict[str, str]:
        """计算风险评估"""
        try:
            if df is None or len(df) < 10:
                return {'level': '🟡 风险未知', 'description': '数据不足'}
            
            # 计算价格波动率
            returns = df['close'].pct_change().dropna()
            volatility = returns.std() * np.sqrt(252)  # 年化波动率
            
            # 日内波动率
            current_high = realtime_data['high']
            current_low = realtime_data['low']
            daily_volatility = (current_high - current_low) / realtime_data['prev_close'] * 100
            
            if volatility > 0.4:
                risk_level = "🔴 风险较高"
                description = "价格波动剧烈"
            elif volatility > 0.25:
                risk_level = "🟡 风险中等"
                description = "价格波动正常"
            else:
                risk_level = "🟢 风险较低"
                description = "价格相对稳定"
            
            return {
                'level': risk_level,
                'description': description,
                'daily_volatility': f"{daily_volatility:.2f}%"
            }
            
        except Exception as e:
            logger.error(f"风险评估计算失败: {e}")
            return {'level': '🟡 风险未知', 'description': '计算异常'}
    
    def generate_comprehensive_rating(self, peak_analysis: Dict, strategy: Dict, risk: Dict) -> str:
        """生成综合评级"""
        try:
            score = 0
            
            # 峰级分析评分
            position = peak_analysis.get('position', '中位震荡')
            if position == "低位运行":
                score += 2
            elif position == "高位运行":
                score -= 1
            
            # 策略评分
            if "买入" in strategy.get('strategy', ''):
                score += 2
            elif "观望" in strategy.get('strategy', ''):
                score += 1
            
            # 风险评分
            if "风险较低" in risk.get('level', ''):
                score += 1
            elif "风险较高" in risk.get('level', ''):
                score -= 1
            
            # 评级映射
            if score >= 4:
                return "⭐⭐⭐⭐⭐ 强烈推荐"
            elif score >= 2:
                return "⭐⭐⭐⭐ 重点关注"
            elif score >= 0:
                return "⭐⭐⭐ 适度关注"
            elif score >= -2:
                return "⭐⭐ 谨慎观望"
            else:
                return "⭐ 暂不建议"
                
        except Exception as e:
            logger.error(f"综合评级计算失败: {e}")
            return "⭐⭐⭐ 评级异常"
    
    def analyze_stock(self, stock_code: str) -> str:
        """完整的股票分析"""
        try:
            logger.info(f"开始分析股票: {stock_code}")
            
            # 获取实时数据
            realtime_data = self.get_stock_realtime_data(stock_code)
            if not realtime_data:
                return f"❌ 无法获取股票 {stock_code} 的实时数据"
            
            # 获取历史数据
            history_df = self.get_stock_history_data(stock_code, days=60)
            if history_df is None:
                return f"❌ 无法获取股票 {stock_code} 的历史数据"
            
            # 各项分析
            peak_analysis = self.calculate_peak_level_analysis(history_df)
            candlestick = self.analyze_candlestick_pattern(history_df)
            volume_analysis = self.analyze_volume(history_df, realtime_data['volume'])
            strategy = self.generate_trading_strategy(peak_analysis, realtime_data)
            risk = self.calculate_risk_assessment(history_df, realtime_data)
            rating = self.generate_comprehensive_rating(peak_analysis, strategy, risk)
            
            # 格式化报告
            change = realtime_data['current'] - realtime_data['prev_close']
            change_pct = (change / realtime_data['prev_close']) * 100
            
            report = f"""⛰️ {realtime_data['name']} ({stock_code}) 真实分析

💰 实时行情 (腾讯财经)
💎 当前价格：¥{realtime_data['current']:.2f} {'📈' if change > 0 else '📉' if change < 0 else '📊'}
📊 涨跌幅度：{change:+.2f} 元 ({change_pct:+.2f}%)
📊 今日区间：¥{realtime_data['low']:.2f} - ¥{realtime_data['high']:.2f}
📊 昨日收盘：¥{realtime_data['prev_close']:.2f}
📊 今日开盘：¥{realtime_data['open']:.2f}
📊 成交量：{realtime_data['volume']/10000:.1f}万

⛰️ 真实峰级派分析
📊 位置判断：{peak_analysis.get('position', '数据不足')}
⛰️ 关键峰级点价格：
📈 前峰 (左三右三验证): ¥{peak_analysis.get('prev_peak', 0):.2f}
📊 中枢价格: ¥{peak_analysis.get('center_price', 0):.2f} 📊 中低位区
📉 前级 (左三右三验证): ¥{peak_analysis.get('prev_valley', 0):.2f}
🚀 突破目标: ¥{peak_analysis.get('breakthrough_target', 0):.2f}
🛡️ 防守底线: ¥{peak_analysis.get('defense_line', 0):.2f}
📊 数据来源: 🔥 腾讯财经真实历史数据
📈 分析详情: {len(history_df)}天/{peak_analysis.get('peak_count', 0)}峰/{peak_analysis.get('valley_count', 0)}级
🎯 突破分析：{peak_analysis.get('breakthrough_analysis', '数据分析中')}
⛰️ 左三右三：📊 等待确认：观察是否形成有效突破
💡 峰级建议：重点关注 {peak_analysis.get('breakthrough_target', 0):.2f} 压力位和 {peak_analysis.get('defense_line', 0):.2f} 支撑位

📈 技术形态分析
{candlestick.get('pattern', '分析中')}：{candlestick.get('description', '数据处理中')}
💡 影线分析：{candlestick.get('shadow_analysis', '计算中')}

📊 成交量分析
📊 {volume_analysis.get('status', '分析中')}：{volume_analysis.get('description', '处理中')}
📊 成交量：{realtime_data['volume']/10000:.1f}万

🎯 真实交易策略
{strategy.get('strategy', '🟡 观望为主')}：{strategy.get('suggestion', '等待信号')}
💡 量能提示：{strategy.get('volume_hint', '保持关注')}

⚠️ 风险评估
{risk.get('level', '🟡 风险未知')}：{risk.get('description', '评估中')}
📊 日内波动率：{risk.get('daily_volatility', '计算中')}

📋 综合评级
{rating}

⏰ 分析时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
🔥 真实数据峰级引擎 v2.0"""

            return report
            
        except Exception as e:
            logger.error(f"股票分析失败: {e}")
            return f"❌ 分析股票 {stock_code} 时发生错误: {str(e)}"

# 创建分析器实例
analyzer = RealStockAnalyzer()

def analyze_stock_by_code(stock_code: str) -> str:
    """通过股票代码进行分析"""
    # 清理股票代码
    code = re.sub(r'[^\d]', '', stock_code)
    if len(code) != 6:
        return f"❌ 股票代码格式错误: {stock_code}，请输入6位数字代码"
    
    return analyzer.analyze_stock(code)

if __name__ == '__main__':
    print("🚀 真实股票分析机器人启动")
    print("💡 输入股票代码进行分析，例如: 600171")
    
    while True:
        try:
            stock_code = input("\n📊 请输入股票代码 (输入'quit'退出): ").strip()
            
            if stock_code.lower() in ['quit', 'exit', 'q']:
                print("👋 感谢使用！")
                break
            
            if not stock_code:
                continue
            
            print("🔍 正在分析中，请稍候...")
            result = analyze_stock_by_code(stock_code)
            print("\n" + "="*80)
            print(result)
            print("="*80)
            
        except KeyboardInterrupt:
            print("\n👋 感谢使用！")
            break
        except Exception as e:
            print(f"❌ 分析过程中发生错误: {e}")
            continue
