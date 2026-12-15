"""领域层：不依赖界面的进制转换核心。"""

from .converter import ConversionResult, Step, convert, validate_input

__all__ = ["ConversionResult", "Step", "convert", "validate_input"]
