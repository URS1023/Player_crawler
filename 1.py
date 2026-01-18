import cloudscraper  # 1. 引入新库
from lxml import etree
import pandas as pd
import time
import random
import re
from typing import List, Dict

class SoFIFAScraper:
    def __init__(self):
        # 2. 修改初始化：不再只定义headers，而是创建一个具有浏览器特征的scraper对象
        # browser参数模拟真实的 Chrome 浏览器行为
        self.scraper = cloudscraper.create_scraper(
            browser={
                'browser': 'chrome',
                'platform': 'windows',
                'desktop': True
            }
        )
        self.base_url = "https://sofifa.com"
        self.players_data = [] 
    
    # ... (clean_value, calculate_potential_score, clean_data 方法保持不变) ...
    def clean_value(self, value_str: str) -> float:
        """清洗身价值，转换为数值（单位：万欧元）"""
        if not value_str or value_str == '-':
            return 0.0
        
        value_str = value_str.strip()
        value_str = value_str.replace('€', '').replace(',', '').strip()
        
        if 'K' in value_str.upper():
            return float(re.sub(r'[^\d.]', '', value_str)) / 10
        elif 'M' in value_str.upper():
            return float(re.sub(r'[^\d.]', '', value_str)) * 100
        else:
            try:
                return float(re.sub(r'[^\d.]', '', value_str)) / 10000
            except:
                return 0.0

    def calculate_potential_score(self, age: int, overall: int, potential: int, value: float) -> float:
        try:
            if age <= 20: age_factor = 1.3
            elif age <= 23: age_factor = 1.2
            elif age <= 25: age_factor = 1.1
            elif age <= 28: age_factor = 1.0
            elif age <= 30: age_factor = 0.9
            else: age_factor = 0.8
            
            value_factor = min(value / 10.0, 100)
            potential_score = age_factor * (potential * 0.4 + overall * 0.3 + value_factor * 0.3)
            return round(potential_score, 2)
        except:
            return 0.0

    def clean_data(self, players: List[Dict]) -> List[Dict]:
        cleaned_players = []
        for player in players:
            try:
                age = int(str(player.get('年龄', 0)).strip())
                overall = int(str(player.get('总评', 0)).strip())
                potential = int(str(player.get('潜力', 0)).strip())
                value_str = str(player.get('身价', '0'))
                value_num = self.clean_value(value_str)
                potential_score = self.calculate_potential_score(age, overall, potential, value_num)
                
                cleaned_player = {
                    '姓名': str(player.get('姓名', '')).strip(),
                    '年龄': age,
                    '总评': overall,
                    '潜力': potential,
                    '身价': value_str,
                    '身价数值': round(value_num, 2),
                    '工资': str(player.get('工资', '')).strip(),
                    '总属性': str(player.get('总属性', '')).strip(),
                    '潜力评分': potential_score
                }
                cleaned_players.append(cleaned_player)
            except Exception as e:
                continue
        return cleaned_players

    def load_page(self, url: str) -> bytes:
        """加载页面内容"""
        time.sleep(random.uniform(2, 4))  # 3. 增加一点延迟，避免请求过快
        try:
            print(f"正在请求: {url}")
            # 4. 使用 self.scraper.get 代替 requests.get
            response = self.scraper.get(url)
            
            if response.status_code == 200:
                with open("页面.html", "a+", encoding="utf-8") as f:
                    f.write(response.text)
                return response.content
            else:
                print(f"请求被拒绝，状态码: {response.status_code}")
                # 打印部分内容查看是否是验证码页面
                # print(response.text[:200]) 
                return b""
        except Exception as e:
            print(f"页面加载失败: {e}")
            return b""
    
    # ... (extract_player_info, scrape_current_page, get_next_page_url 等其他方法保持不变) ...

    def extract_player_info(self, html_content: bytes) -> List[Dict]:
        if not html_content:
            return []
        html = etree.HTML(html_content)
        player_rows = html.xpath("//table/tbody/tr")
        players = []
        for row in player_rows:
            try:
                # 提取逻辑保持不变，但增加容错
                name_list = row.xpath(".//td[2]/a/div/text()") # 部分页面结构可能微调，sofifa有时在a标签下有div
                if not name_list:
                    name_list = row.xpath(".//td[2]/a/text()")
                name = name_list[0].strip() if name_list else "Unknown"

                age = row.xpath(".//td[@data-col='ae']/text()")[0].strip()
                overall = row.xpath(".//td[@data-col='oa']//em/text()")[0].strip()
                potential = row.xpath(".//td[@data-col='pt']//em/text()")[0].strip()
                value = row.xpath(".//td[@data-col='vl']/text()")[0].strip()
                wage = row.xpath(".//td[@data-col='wg']/text()")[0].strip()
                total = row.xpath(".//td[@data-col='tt']//em/text()")[0].strip()

                players.append({
                    "姓名": name, "年龄": age, "总评": overall,
                    "潜力": potential, "身价": value, "工资": wage, "总属性": total
                })
            except Exception as e:
                continue
        return players

    def get_next_page_url(self, html_content: bytes) -> str:
        if not html_content: return False
        html = etree.HTML(html_content)
        # 兼容两种分页按钮
        next_btn = html.xpath("//a[contains(@class, 'btn-next')]/@href") # 新版可能样式
        if not next_btn:
            pagination_links = html.xpath("//div[@class='pagination']/a/@href")
            if pagination_links and 'offset=' in pagination_links[-1]:
                return self.base_url + pagination_links[-1]
        else:
            return self.base_url + next_btn[0]
        return False

    def scrape_multiple_pages(self, start_url: str, max_pages: int = 5) -> List[Dict]:
        current_url = start_url
        all_players = []
        page_count = 0
        
        while current_url and page_count < max_pages:
            print(f"正在爬取第 {page_count + 1} 页...")
            content = self.load_page(current_url)
            players = self.extract_player_info(content)
            
            if players:
                all_players.extend(players)
                print(f"本页爬取了 {len(players)} 名球员")
                self.save_to_csv(all_players)
            else:
                print("本页未爬取到数据或已被反爬拦截")
                break # 如果没取到数据，通常应该停止，防止死循环
            
            current_url = self.get_next_page_url(content)
            page_count += 1
        
        return all_players
    
    def save_to_csv(self, data: List[Dict], filename: str = 'players_data.csv'):
        if not data: return
        cleaned_data = self.clean_data(data)
        cleaned_data.sort(key=lambda x: x.get('潜力评分', 0), reverse=True)
        df = pd.DataFrame(cleaned_data)
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"✅ 数据已保存 (累计 {len(cleaned_data)} 条)")
    
    def run(self):
        # 注意：start_url 如果带有 hl=zh-CN 可能会导致重定向，建议保持纯净
        start_url = "https://sofifa.com/players?type=all&na%5B%5D=155"
        print("开始爬取SoFIFA球员数据...")
        players_data = self.scrape_multiple_pages(start_url, max_pages=1)
        print(f"\n爬取完成！总共爬取了 {len(players_data)} 名球员的数据")

if __name__ == "__main__":
    scraper = SoFIFAScraper()
    scraper.run()