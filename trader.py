import time
import math
import pandas as pd
from calcs import normalize, setOpacity
from text import drawText, getFontSizeWrapped
from importHelperFunctions import getData


def refineDate(date, scale):
    if scale.lower() == "day" or scale.lower() == "d":
        return f"{date[8:11]}/{date[5:7]}"
    elif scale.lower() == "year" or scale.lower() == "y":
        return f"{date[5:7]}/'{date[2:4]}"
    else:
        raise NotImplementedError


def titleName(text):
    return ' '.join([word if word.upper() == word else word.capitalize() for word in text.split()])


class Stock:
    def __init__(self, pygame, screenWidth, screenHeight, name, dataframe, colorSys, fonts):
        self.w = screenWidth
        self.h = screenHeight
        self.df = dataframe
        self.fonts = fonts
        self.colorSys = colorSys
        self.fontSize = 18

        # Get company info
        self.data = getData(name)
        wantedKeys = ['company name', 'ticker', 'industry', 'description']
        self.data = dict((key, self.data[key]) for key in wantedKeys if key in self.data)

        # Ensure 'Date' is a datetime column and remove timezone information
        self.df['Date'] = pd.to_datetime(self.df['Date']).dt.tz_localize(None)

        # Adjust Date column to make the latest date the current time
        most_recent_date = self.df['Date'].max()
        current_time = pd.Timestamp.now()
        time_offset = current_time - most_recent_date
        self.df['Date'] = self.df['Date'] + time_offset

        self.splitProp = 3/5
        self.all = StockGraph(self, pygame, self.w * self.splitProp, self.h / 3, name, self.df, colorSys, fonts, self.fontSize, "All Time")
        self.year = StockGraph(self, pygame, self.w * self.splitProp, self.h / 3, name, self.df, colorSys, fonts, self.fontSize, "Past Year")
        self.month = StockGraph(self, pygame, self.w * self.splitProp, self.h / 3, name, self.df, colorSys, fonts, self.fontSize, "Past Month")
        self.graphs = [self.all, self.year, self.month]

        # Calcs
        self.growthRatesYearlyDf = []
        self.growthRatesMonthlyDf = []
        self.varianceMonthlyGrowthPastYear = None
        self.varianceYearlyGrowthRate = None
        self.varianceMonthlyGrowthRate = None
        self.averageMonthlyGrowthPastYear = None
        self.averageYearlyGrowthRate = None
        self.averageMonthlyGrowthRate = None
        self.growthRatesYearly = None
        self.startOfYearDf = None
        self.earliestYears = None
        self.growthRatesMonthly = None
        self.startOfMonthDf = None
        self.earliestDates = None
        self.growthData = None

        self.calcs()

        # Calcs graph
        yearsThreshold = 10
        self.growthInfoGraph = StockGraph(self, pygame, self.w * (1 - self.splitProp), self.h / 3, name, self.growthRatesYearlyDf if len(self.growthRatesYearlyDf) > yearsThreshold else self.growthRatesMonthlyDf, colorSys, fonts, self.fontSize, ('Yearly' if len(self.growthRatesYearlyDf) > yearsThreshold else 'Monthly') + " Growth")

    def calcs(self):
        self.earliestDates = []
        grouped = self.df.groupby([self.df['Date'].dt.year, self.df['Date'].dt.month])

        for _, group in grouped:
            earliestDate = group['Date'].min()
            self.earliestDates.append(group.loc[group['Date'] == earliestDate])

        self.startOfMonthDf = pd.concat(self.earliestDates)

        self.growthRatesMonthly = []  # To store the monthly growth rates
        rowsMonthly = self.startOfMonthDf.reset_index()  # Reset index to access rows by position

        for i in range(1, len(rowsMonthly) - 1):  # Skip the first and last months
            currentClose = rowsMonthly.loc[i, 'Close']
            nextMonthClose = rowsMonthly.loc[i + 1, 'Close']
            growthRate = (nextMonthClose - currentClose) / currentClose
            self.growthRatesMonthly.append({'Date': rowsMonthly.loc[i, 'Date'], 'currentMonth': rowsMonthly.loc[i, 'Date'], 'nextMonth': rowsMonthly.loc[i + 1, 'Date'], 'growthRate': growthRate})

        self.earliestYears = []
        groupedYearly = self.df.groupby(self.df['Date'].dt.year)

        for _, group in groupedYearly:
            earliestDate = group['Date'].min()
            self.earliestYears.append(group.loc[group['Date'] == earliestDate])

        self.startOfYearDf = pd.concat(self.earliestYears)

        self.growthRatesYearly = []  # To store the yearly growth rates
        rowsYearly = self.startOfYearDf.reset_index()  # Reset index to access rows by position

        for i in range(1, len(rowsYearly) - 1):  # Skip the first and last years
            currentClose = rowsYearly.loc[i, 'Close']
            nextYearClose = rowsYearly.loc[i + 1, 'Close']
            growthRate = (nextYearClose - currentClose) / currentClose
            self.growthRatesYearly.append({'Date': rowsYearly.loc[i, 'Date'], 'currentYear': rowsYearly.loc[i, 'Date'], 'nextYear': rowsYearly.loc[i + 1, 'Date'], 'growthRate': growthRate})

        # Calculate average growth rates and variances
        self.averageMonthlyGrowthRate = sum([x['growthRate'] for x in self.growthRatesMonthly]) / len(self.growthRatesMonthly) if self.growthRatesMonthly else 0
        self.averageYearlyGrowthRate = sum([x['growthRate'] for x in self.growthRatesYearly]) / len(self.growthRatesYearly) if self.growthRatesYearly else 0

        # Filter growth rates from the past year (ensure only the last 12 months are included)
        pastYear = pd.Timestamp.now() - pd.Timedelta(days=365)
        recentMonthlyRates = [x['growthRate'] for x in self.growthRatesMonthly if pd.to_datetime(x['currentMonth']) >= pastYear]
        self.averageMonthlyGrowthPastYear = sum(recentMonthlyRates) / len(recentMonthlyRates) if recentMonthlyRates else 0

        # Variance calculations
        self.varianceMonthlyGrowthRate = (sum([math.fabs(x['growthRate'] - self.averageMonthlyGrowthRate) for x in self.growthRatesMonthly]) / len(self.growthRatesMonthly)) if self.growthRatesMonthly else 0
        self.varianceYearlyGrowthRate = (sum([math.fabs(x['growthRate'] - self.averageYearlyGrowthRate) for x in self.growthRatesYearly]) / len(self.growthRatesYearly)) if self.growthRatesYearly else 0
        self.varianceMonthlyGrowthPastYear = (sum([math.fabs(x - self.averageMonthlyGrowthPastYear) for x in recentMonthlyRates]) / len(recentMonthlyRates)) if recentMonthlyRates else 0

        # Convert growth rates to DataFrames for analysis if needed
        self.growthRatesMonthlyDf = pd.DataFrame(self.growthRatesMonthly)
        self.growthRatesYearlyDf = pd.DataFrame(self.growthRatesYearly)

    def blit(self, s):
        for i, g in enumerate(self.graphs):
            g.blit(s, 0, round(i * self.h / 3))

        borderWidth = 20
        runningY = borderWidth
        for i, item in enumerate(self.data.keys()):
            sizes = getFontSizeWrapped(self.fonts["bold28"], titleName(str(item)), self.w / 3 - borderWidth * 2)
            drawText(s, self.colorSys.light, self.fonts["bold28"], self.w * self.splitProp + borderWidth, runningY, titleName(str(item)), maxLen=(self.w * (1 - self.splitProp) - borderWidth * 2))
            runningY += sizes[1]
            sizes = getFontSizeWrapped(self.fonts["regular20"], str(self.data[item]), self.w / 3 - borderWidth * 2)
            drawText(s, self.colorSys.light, self.fonts["regular20"], self.w * self.splitProp + borderWidth, runningY, str(self.data[item]), maxLen=(self.w * (1 - self.splitProp) - borderWidth * 2))
            runningY += sizes[1]

        self.growthInfoGraph.blit(s, self.w * self.splitProp, runningY)
        runningY += self.growthInfoGraph.surUI.get_height() + 20

        self.growthData = {"Average Monthly Rate": self.averageMonthlyGrowthRate,
                           "Monthly Rate Variance": self.varianceMonthlyGrowthRate,
                           "Average Yearly Rate": self.averageYearlyGrowthRate,
                           "Yearly Rate Variance": self.varianceYearlyGrowthRate,
                           "Average Past Year Monthly Rate": self.averageMonthlyGrowthPastYear,
                           "Past Year Monthly Rate Variance": self.varianceMonthlyGrowthPastYear}
        for i, item in enumerate(self.growthData.keys()):
            sizes = getFontSizeWrapped(self.fonts[f"bold{self.fontSize + 6}"], titleName(str(item)) + ": ", self.w / 3 - borderWidth * 2)
            drawText(s, self.colorSys.light, self.fonts[f"bold{self.fontSize + 6}"], self.w * self.splitProp + borderWidth, runningY, titleName(str(item)) + ": ", maxLen=(self.w * (1 - self.splitProp) - borderWidth * 2))
            drawText(s, self.colorSys.light, self.fonts[f"regular{self.fontSize - 2}"], self.w * self.splitProp + borderWidth + sizes[0] + 10, runningY + sizes[1] / 2 + 2, str(round(100 * self.growthData[item], 2)) + "%", maxLen=(self.w * (1 - self.splitProp) - borderWidth * 2), centeredVertically=True)
            runningY += sizes[1]
        runningY = runningY + (self.h - runningY) / 2 - 5
        drawText(s, self.colorSys.light, self.fonts[f"regular{self.fontSize - 2}"], self.w * (self.splitProp + (1 - self.splitProp) / 2), runningY, "press [backspace] to search another stock", maxLen=(self.w * (1 - self.splitProp) - borderWidth * 2), justify="center", centeredVertically=True)


class StockGraph:
    def __init__(self, stockHandler, pygame, w, h, name, dataframe, colorSys, fonts, fontSize, graphScale):
        self.stockHandler = stockHandler
        self.df = dataframe
        self.UIBorderWidth = 150
        self.w = w - 1
        self.h = h - 1
        self.sur = pygame.Surface((w - self.UIBorderWidth, h - self.UIBorderWidth)).convert_alpha()
        self.surUI = pygame.Surface((w, h + 1)).convert_alpha()
        self.sur.fill(setOpacity(colorSys.dark, 10))
        self.surUI.fill(setOpacity(colorSys.dark, 10))
        self.name = name
        self.cols = colorSys
        self.fonts = fonts
        self.fontSize = fontSize

        self.graphScale = graphScale
        self.size = len(self.df['Date'])
        self.using = []

        if self.graphScale == "All Time":
            # Use all data points with even spacing
            spacing = 1 if self.size < 100 else int(self.size ** 0.5)
            for i in range(self.size):
                if i % spacing == 0 or i == (self.size - 1):
                    self.using.append(self.df['Close'].iloc[i])

        elif self.graphScale == "Past Year":
            # Filter the past year's data without modifying the structure
            one_year_ago = pd.Timestamp.now() - pd.Timedelta(days=365)
            filtered_df = self.df[self.df['Date'] >= one_year_ago]
            spacing = 1 if len(filtered_df) < 100 else int(len(filtered_df) ** 0.1)
            for i in range(len(filtered_df)):
                if i % spacing == 0 or i == (len(filtered_df) - 1):
                    self.using.append(filtered_df['Close'].iloc[i])

        elif self.graphScale == "Past Month":
            # Filter the past month's data without modifying the structure
            one_month_ago = pd.Timestamp.now() - pd.Timedelta(days=30)
            filtered_df = self.df[self.df['Date'] >= one_month_ago]
            spacing = 1
            for i in range(len(filtered_df)):
                if i % spacing == 0 or i == (len(filtered_df) - 1):
                    self.using.append(filtered_df['Open'].iloc[i])
                    self.using.append(filtered_df['Close'].iloc[i])

        elif self.graphScale.find("Growth") != -1:
            spacing = 1
            for i in range(len(self.df)):
                if i % spacing == 0 or i == (len(self.df) - 1):
                    self.using.append(self.df['growthRate'].iloc[i])

        self.cords = [[]] * len(self.using)
        if colorSys is not None:
            self.buildSur(pygame, colorSys, fonts)

    def buildSur(self, pygame, colorSys, fonts):
        # Data
        st = time.time()

        for _, p in enumerate(self.using):
            self.cords[_] = [(self.w - self.UIBorderWidth) * ((_ + 1) / (len(self.using) + 1)), (self.h - self.UIBorderWidth) - (self.h - self.UIBorderWidth) * normalize(p, min(self.using), max(self.using), True) + (1 if p == max(self.using) else 0)]
        for _, c in enumerate(self.cords):
            if _ != (len(self.using) - 1):
                pygame.draw.line(self.sur, colorSys.medium, self.cords[_], self.cords[_ + 1], 1)
            pygame.draw.circle(self.sur, colorSys.dark, (self.cords[_][0] + 1, self.cords[_][1] + 1), 2)
            pygame.draw.circle(self.sur, colorSys.light, self.cords[_], 1)

        # UI
        drawText(self.surUI, colorSys.red, fonts[f"bold{self.fontSize * 2}"], self.w / 2, self.UIBorderWidth / 3, f"{titleName(self.stockHandler.data['company name']) if len(self.stockHandler.data['company name']) < (12 if (self.graphScale.find('Growth') != -1) else 18) else self.name} ~ {self.graphScale}" + (f" ~ {round(100 * (self.using[-1] - self.using[0]) / self.using[0], 2)}%" if (self.graphScale.find("Growth") == -1) else ""), justify="middle", centeredVertically=True)

        time_delta = pd.Timedelta(days=365) if self.graphScale == "Past Year" else pd.Timedelta(days=30) if self.graphScale == "Past Month" else pd.Timedelta(0)
        filtered_df = self.df if self.graphScale == "All Time" or self.graphScale.find("Growth") != -1 else self.df[self.df['Date'] >= pd.Timestamp.now() - time_delta]

        numTicks = (10, 5)
        for _ in range(numTicks[0] + 1):
            x_pos = _ / numTicks[0] * (self.w - self.UIBorderWidth) + self.UIBorderWidth / 2
            y_pos = round(self.h + self.h / 20) - self.UIBorderWidth / 2

            pygame.draw.line(self.surUI, colorSys.red, (x_pos, self.h - self.UIBorderWidth / 2), (x_pos, round(self.h + self.h / 30) - self.UIBorderWidth / 2))

            date_index = int((_ / numTicks[0]) * (len(filtered_df) - 1))
            date_format = "y" if self.graphScale == "All Time" or self.graphScale.find("Growth") != -1 else "d"
            date = str(filtered_df['Date'].iloc[date_index])
            drawText(self.surUI, colorSys.red, fonts[f"bold{self.fontSize - 4}"], x_pos, y_pos, refineDate(date, date_format))

        for _ in range(numTicks[1] + 1):
            y_pos = _ / numTicks[1] * (self.h - self.UIBorderWidth) + self.UIBorderWidth / 2
            x_pos = self.UIBorderWidth / 2

            price = max(self.using) - (_ / numTicks[1]) * (max(self.using) - min(self.using))

            pygame.draw.line(self.surUI, colorSys.red, (x_pos - round(self.w / 100), y_pos), (self.UIBorderWidth / 2, y_pos))
            drawText(self.surUI, colorSys.red, fonts[f"bold{self.fontSize - 4}"], x_pos - round(self.w / 80), y_pos, str(round(price * (100 if self.graphScale == "Growth" else 1), 2 if self.graphScale == "Growth" else 0)) + ("%" if self.graphScale == "Growth" else ""), justify="right", centeredVertically=True)

        if self.graphScale.find("Growth") != -1:
            if min(self.using) < 0 < max(self.using):
                y = (max(self.using) / (max(self.using) - min(self.using))) * self.sur.get_height()
                num = 61
                for _ in range(num):
                    if _ % 2 == 0:
                        pygame.draw.line(self.sur, colorSys.red, (_ / num * self.sur.get_width(), y), ((_ + 1) / num * self.sur.get_width(), y), 1)

        print(f"Time to build (size {len(self.using)}) sur: %0.3f" % (time.time() - st))

    def blit(self, s, x, y):
        s.blit(self.surUI, (x, y))
        s.blit(self.sur, (x + self.UIBorderWidth / 2, y + self.UIBorderWidth / 2))

    def buildInfoBox(self, ):
        raise NotImplementedError
