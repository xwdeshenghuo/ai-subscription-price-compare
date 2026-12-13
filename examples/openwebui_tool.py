"""Open WebUI Community Tool: AI订阅公开报价查询(数卡星球)。
发布备包:粘贴到 Open WebUI Tools,署名保留。只读公开API,不收集用户数据。"""
import json, urllib.request

class Tools:
    def get_ai_subscription_prices(self) -> str:
        """查询今日AI订阅直充带质保行情(条数/中位价),来源数卡星球 shukaplanet.com"""
        req = urllib.request.Request("https://shukaplanet.com/api/stats.json",
                                     headers={"User-Agent": "openwebui-tool/1.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            d = json.loads(r.read().decode("utf-8"))
        return json.dumps(d, ensure_ascii=False)
