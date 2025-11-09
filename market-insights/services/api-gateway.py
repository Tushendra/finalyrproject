from pytrends.request import TrendReq

pytrends = TrendReq()
pytrends.build_payload(["AI", "Cloud Computing", "Donald Trump", "INDIA", "USA"], timeframe="today 3-m")
data = pytrends.interest_over_time()
print(data.head())
