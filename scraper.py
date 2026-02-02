import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
import time
import os

# 山东省排名前50医院名单
TOP_HOSPITALS = [
    "山东大学齐鲁医院", "山东第一医科大学附属省立医院", "青岛大学附属医院", "山东大学第二医院",
    "山东第一医科大学第一附属医院", "烟台毓璜顶医院", "山东中医药大学附属医院", "济南市中心医院",
    "潍坊市人民医院", "临沂市人民医院", "济宁医学院附属医院", "泰安市中心医院",
    "滨州医学院附属医院", "德州市人民医院", "聊城市人民医院", "枣庄市市立医院",
    "日照市人民医院", "威海市立医院", "菏泽市立医院", "淄博市第一医院",
    "山东省千佛山医院", "山东省立第三医院", "山东省肿瘤医院", "山东省胸科医院",
    "山东省精神卫生中心", "山东省眼科医院", "山东省皮肤病医院", "山东省妇幼保健院",
    "济南市第一人民医院", "济南市第二人民医院", "济南市第三人民医院", "济南市第四人民医院",
    "济南市第五人民医院", "青岛市中心医院", "青岛市市立医院", "青岛市海慈医疗集团",
    "青岛市妇儿医院", "淄博市中心医院", "淄博市中医医院", "枣庄市中医医院",
    "东营市人民医院", "东营市中医院", "烟台市烟台山医院", "烟台市中医医院",
    "潍坊市中医院", "济宁市第一人民医院", "泰安市中医医院", "威海市中心医院",
    "日照市中医医院", "临沂市中医医院"
]

KEYWORDS = ["互联网医院", "掌上医院"]

def fetch_bidding_info(keyword):
    """
    从山东省政府采购网抓取特定关键词的招标信息
    """
    url = "http://www.ccgp-shandong.gov.cn/search"
    params = {
        "title": keyword,
        "type": "01",  # 项目信息
        "area": "",
        "cityType": ""
    }
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": "http://www.ccgp-shandong.gov.cn/sdgp2017/site/list-sx.jsp?colcode=0201"
    }
    
    results = []
    max_retries = 3
    response = None
    for attempt in range(max_retries):
        try:
            response = requests.get(url, params=params, headers=headers, timeout=30)
            if response.status_code == 200:
                break
            else:
                print(f"请求失败，状态码: {response.status_code}，重试中 ({attempt+1}/{max_retries})...")
                time.sleep(5)
        except Exception as e:
            print(f"请求异常: {e}，重试中 ({attempt+1}/{max_retries})...")
            time.sleep(5)
    
    if response is None or response.status_code != 200:
        print(f"关键词 {keyword} 抓取失败，已达到最大重试次数。")
        return []

    try:
        soup = BeautifulSoup(response.text, 'html.parser')
        # 尝试多种可能的选择器
        items = soup.select('.el-card') or soup.select('.list-item') or soup.select('div[class*="item"]')
        
        for item in items:
            title_elem = item.select_one('.title') or item.select_one('a') or item.select_one('h3')
            date_elem = item.select_one('.date') or item.select_one('span')
            
            if title_elem:
                title = title_elem.get_text(strip=True)
                link = title_elem.get('href', '')
                if link and not link.startswith('http'):
                    link = "http://www.ccgp-shandong.gov.cn" + link
                
                date_str = date_elem.get_text(strip=True) if date_elem else datetime.now().strftime('%Y-%m-%d')
                
                # 检查是否属于 Top 50 医院
                hospital_found = "未知医院"
                for hospital in TOP_HOSPITALS:
                    if hospital in title:
                        hospital_found = hospital
                        break
                
                if hospital_found != "未知医院":
                    results.append({
                        "医院": hospital_found,
                        "标题": title,
                        "日期": date_str,
                        "链接": link,
                        "关键词": keyword
                    })
    except Exception as e:
        print(f"解析关键词 {keyword} 的内容时出错: {e}")
    
    return results

def main():
    all_results = []
    for kw in KEYWORDS:
        print(f"正在抓取关键词: {kw}...")
        results = fetch_bidding_info(kw)
        all_results.extend(results)
        time.sleep(2)
    
    if all_results:
        df = pd.DataFrame(all_results)
        df = df.drop_duplicates(subset=['标题', '链接'])
        
        output_file = "shandong_hospital_bidding.csv"
        if os.path.exists(output_file):
            old_df = pd.read_csv(output_file)
            combined_df = pd.concat([old_df, df]).drop_duplicates(subset=['标题', '链接'])
            combined_df.to_csv(output_file, index=False, encoding='utf-8-sig')
            print(f"已更新数据，共 {len(combined_df)} 条记录。")
        else:
            df.to_csv(output_file, index=False, encoding='utf-8-sig')
            print(f"已创建新数据文件，共 {len(df)} 条记录。")
    else:
        print("未发现匹配的招标信息。")

if __name__ == "__main__":
    main()
