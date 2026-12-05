"""STT compress module - filters noisy tool output."""

from stt.compress.base import FALLBACK_RULE, CompressionRule
from stt.compress.dir_listings import DirListingRule, compress_dir_listing, is_important_line
from stt.compress.git_diff import GitDiffRule, compress_git_diff
from stt.compress.registry import CompressionRegistry, compress, get_registry
from stt.compress.test_runner import PytestRule, JestRule, compress_pytest, compress_jest

__all__ = [
    "CompressionRule",
    "FALLBACK_RULE",
    "CompressionRegistry",
    "get_registry",
    "compress",
    "is_important_line",
    "compress_dir_listing",
    "DirListingRule",
    "compress_git_diff",
    "GitDiffRule",
    "compress_pytest",
    "PytestRule",
    "compress_jest",
    "JestRule",
]
