"""
Anwendung:
    python roulette/main.py
"""


try:
    from roulette.ui import RouletteApp
except ModuleNotFoundError:
    from ui import RouletteApp

if __name__ == "__main__":
    app = RouletteApp()
    app.mainloop()
