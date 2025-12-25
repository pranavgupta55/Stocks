from setuptools import setup

APP = ['main_screen.py']  # Entry-point script
DATA_FILES = ['companies.csv', ('fonts', ['fonts/Montserrat-Bold.ttf',
                                          'fonts/Montserrat-Regular.ttf'])]  # Additional files to include
OPTIONS = {
    'plist': {
        'CFBundleName': 'Jackpot',  # Set the app name
    },
    'argv_emulation': True,  # Ensures correct argument parsing
    'packages': ['pygame', 'pandas', 'pandas._libs.testing', 'yfinance', 'numpy', 'cmath'],  # Third-party libraries
    'includes': ['calcs', 'fontDict', 'importHelperFunctions', 'text', 'trader'],  # Project modules
}

setup(
    app=APP,
    data_files=DATA_FILES,
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
)
