import os

class ImageView:
    """Thin wrapper around a drawing library. 
    Uses a 'headless' approach to be compatible with automated testing environments."""

    def __init__(self):
        # בדיקה האם הסביבה תומכת בגרפיקה (לפי משתנה סביבה DISPLAY)
        # בסביבות שרת (כמו VPL) המשתנה הזה בדרך כלל לא קיים.
        self.is_supported = os.environ.get('DISPLAY') is not None

    def draw_rect(self, x: int, y: int, width: int, height: int, color: tuple) -> None:
        if not self.is_supported:
            return  # במצב בדיקה, הפעולה לא מבצעת כלום
        
        # כאן יבואו הקריאות לספרייה הגרפית האמיתית (למשל pygame)
        # לדוגמה: pygame.draw.rect(self.screen, color, (x, y, width, height))
        pass

    def draw_text(self, text: str, x: int, y: int) -> None:
        if not self.is_supported:
            return  # במצב בדיקה, הפעולה לא מבצעת כלום
        
        # כאן יבואו הקריאות לספרייה הגרפית האמיתית
        pass

    def refresh(self) -> None:
        if not self.is_supported:
            return  # במצב בדיקה, הפעולה לא מבצעת כלום
        
        # כאן יבואו הקריאות לעדכון המסך
        pass