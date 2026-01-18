import requests
from lxml import etree
import pandas as pd
import time
import random
import re
from typing import List, Dict

class SoFIFAScraper:
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        self.base_url = "https://sofifa.com"
        self.players_data = []  # 存储所有爬取的球员数据
    
    def clean_value(self, value_str: str) -> float:
        """清洗身价值，转换为数值（单位：万欧元）"""
        if not value_str or value_str == '-':
            return 0.0
        
        value_str = value_str.strip()
        # 移除货币符号和空格
        value_str = value_str.replace('€', '').replace(',', '').strip()
        
        # 处理K（千）和M（百万）
        if 'K' in value_str.upper():
            return float(re.sub(r'[^\d.]', '', value_str)) / 10  # K转换为万
        elif 'M' in value_str.upper():
            return float(re.sub(r'[^\d.]', '', value_str)) * 100  # M转换为万
        else:
            try:
                return float(re.sub(r'[^\d.]', '', value_str)) / 10000  # 假设是欧元，转换为万
            except:
                return 0.0
    
    def calculate_potential_score(self, age: int, overall: int, potential: int, value: float) -> float:
        """计算潜力评分
        公式：年龄因子 * (潜力评分 * 0.4 + 当前能力 * 0.3 + 身价因子 * 0.3)
        年龄越小，潜力越大
        """
        try:
            # 年龄因子：25岁以下有加成，30岁以上降分
            if age <= 20:
                age_factor = 1.3
            elif age <= 23:
                age_factor = 1.2
            elif age <= 25:
                age_factor = 1.1
            elif age <= 28:
                age_factor = 1.0
            elif age <= 30:
                age_factor = 0.9
            else:
                age_factor = 0.8
            
            # 身价因子（归一化到0-100）
            value_factor = min(value / 10.0, 100)  # 假设1000万欧元为满分
            
            # 潜力评分计算
            potential_score = age_factor * (
                potential * 0.4 +      # 潜力值权重40%
                overall * 0.3 +        # 当前能力权重30%
                value_factor * 0.3     # 身价权重30%
            )
            
            return round(potential_score, 2)
        except:
            return 0.0
    
    def clean_data(self, players: List[Dict]) -> List[Dict]:
        """数据清洗"""
        cleaned_players = []
        
        for player in players:
            try:
                # 清洗年龄
                age = int(str(player.get('年龄', 0)).strip())
                
                # 清洗总评和潜力
                overall = int(str(player.get('总评', 0)).strip())
                potential = int(str(player.get('潜力', 0)).strip())
                
                # 清洗身价
                value_str = str(player.get('身价', '0'))
                value_num = self.clean_value(value_str)
                
                # 计算潜力评分
                potential_score = self.calculate_potential_score(age, overall, potential, value_num)
                
                # 构建清洗后的数据
                cleaned_player = {
                    '姓名': str(player.get('姓名', '')).strip(),
                    '年龄': age,
                    '总评': overall,
                    '潜力': potential,
                    '身价': value_str,  # 保留原始格式
                    '身价数值': round(value_num, 2),  # 添加数值字段
                    '工资': str(player.get('工资', '')).strip(),
                    '总属性': str(player.get('总属性', '')).strip(),
                    '潜力评分': potential_score
                }
                
                cleaned_players.append(cleaned_player)
            except Exception as e:
                print(f"清洗数据时出错（跳过该条）: {e}")
                continue
        
        return cleaned_players
    
    def load_page(self, url: str) -> str:
        """加载页面内容"""
        time.sleep(random.uniform(0.5, 1.5))  # 随机延迟避免被封
        try:
            response = requests.get(url, headers=self.headers, verify=False)
            response.raise_for_status()  # 抛出HTTP错误
            return response.content
        except requests.exceptions.RequestException as e:
            print(f"页面加载失败: {e}")
            return b""
    
    def extract_player_info(self, html_content: bytes) -> List[Dict]:
        """从页面内容提取球员信息"""
        if not html_content:
            return []
        
        html = etree.HTML(html_content)
        
        # 获取所有球员行
        player_rows = html.xpath("//table/tbody/tr")
        
        players = []
        for row in player_rows:
            try:
                name = row.xpath(".//td[2]/a/text()")[0].strip()
                age = row.xpath(".//td[@data-col='ae']/text()")[0].strip()
                overall = row.xpath(".//td[@data-col='oa']//em/text()")[0].strip()
                potential = row.xpath(".//td[@data-col='pt']//em/text()")[0].strip()
                value = row.xpath(".//td[@data-col='vl']/text()")[0].strip()
                wage = row.xpath(".//td[@data-col='wg']/text()")[0].strip()
                total = row.xpath(".//td[@data-col='tt']//em/text()")[0].strip()

                players.append({
                    "姓名": name,
                    "年龄": age,
                    "总评": overall,
                    "潜力": potential,
                    "身价": value,
                    "工资": wage,
                    "总属性": total
                })
                
            except Exception as e:
                print(f"解析球员信息时出错: {e}")
                continue
        
        return players
    
    def scrape_current_page(self, url: str) -> List[Dict]:
        """爬取当前页面的球员信息"""
        content = self.load_page(url)
        return self.extract_player_info(content)
    
    def get_next_page_url(self, html_content: bytes) -> str:
        """获取下一页链接"""
        if not html_content:
            return False
        
        html = etree.HTML(html_content)
        
        # # 查找分页链接（修正：优先找"Next"按钮，更准确）
        # next_page_link = html.xpath("//div[@class='pagination']/a[text()='Next']/@href")
        
        # if next_page_link:
        #     return self.base_url + next_page_link[0]
        
        # 兼容原逻辑（备用）
        pagination_links = html.xpath("//div[@class='pagination']/a/@href")
        if pagination_links and 'offset=' in pagination_links[-1]:
            return self.base_url + pagination_links[-1]
        
        return False
    
    def scrape_multiple_pages(self, start_url: str, max_pages: int = 5) -> List[Dict]:
        """爬取多页数据（实时保存）"""
        current_url = start_url
        all_players = []
        page_count = 0
        
        while current_url and page_count < max_pages:
            print(f"正在爬取第 {page_count + 1} 页: {current_url}")
            
            # 爬取当前页面
            content = self.load_page(current_url)
            players = self.extract_player_info(content)
            
            if players:
                all_players.extend(players)
                print(f"本页爬取了 {len(players)} 名球员")
                
                # 实时保存：每爬取一页就保存一次完整数据
                self.save_to_csv(all_players)
            else:
                print("本页未爬取到任何球员数据")
            
            # 获取下一页链接
            current_url = self.get_next_page_url(content)
            page_count += 1
            
            # 随机延迟（避免反爬）
            time.sleep(random.uniform(1, 2))
        
        return all_players
    
    def save_to_csv(self, data: List[Dict], filename: str = 'players_data.csv'):
        """保存数据到CSV文件（覆盖式保存，保证数据最新）"""
        if not data:
            print("无数据可保存")
            return
        
        # 数据清洗
        cleaned_data = self.clean_data(data)
        
        # 按潜力评分排序
        cleaned_data.sort(key=lambda x: x.get('潜力评分', 0), reverse=True)
        
        df = pd.DataFrame(cleaned_data)
        # 用utf-8-sig编码，避免Excel打开乱码
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"✅ 数据已实时保存到 {filename} (累计 {len(cleaned_data)} 条)")
    
    def run(self):
        """运行爬虫"""
        # 修改起始链接为你指定的地址
        start_url = "https://sofifa.com/players?type=all&na%5B%5D=155"
        
        print("开始爬取SoFIFA球员数据...")
        print(f"起始链接: {start_url}")
        
        # 爬取前100页（可根据需要调整）
        players_data = self.scrape_multiple_pages(start_url, max_pages=10)
        
        print(f"\n爬取完成！总共爬取了 {len(players_data)} 名球员的数据")
        
        # 最终再保存一次（双重保障）
        self.save_to_csv(players_data)
        
        # 显示前几行数据预览
        if players_data:
            df = pd.DataFrame(players_data)
            print("\n前5行数据预览:")
            print(df.head())

# 使用示例
if __name__ == "__main__":
    scraper = SoFIFAScraper()
    scraper.run()