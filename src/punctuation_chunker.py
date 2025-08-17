# Utility for splitting transcribed text on punctuation (period, semicolon, brackets, dash)
import re

def split_on_punctuation(text):
    # Split on period, semicolon, dash, or any bracket
    pattern = r'(?<=[\.;\-\[\](){}])\s+'  # split after these punctuations
    return re.split(pattern, text)
