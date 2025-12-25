import yfinance as yf
import pandas as pd
import time

allData = pd.read_csv("companies.csv")
allTickers = set(allData['ticker'])


def downloadStockData(ticker):
    try:
        st = time.time()
        stock_data = yf.Ticker(ticker)
        hist_data = stock_data.history(period="max")
        print(f"Data for {ticker} successfully retrieved.")
        print(f"{len(hist_data)} lines imported")
        print(f"Time to load: %0.4fs" % (time.time() - st))
        return hist_data
    except Exception as e:
        print(f"An error occurred: {e}")
        return None


def tickerExists(ticker):
    return ticker in allTickers


def getData(ticker):
    return allData.loc[allData["ticker"] == ticker].iloc[0].to_dict()
