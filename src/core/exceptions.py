#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import Optional, Any


class FinancialAppException(Exception):
    """Base exception for the financial application."""
    
    def __init__(self, message: str, details: Optional[Any] = None):
        super().__init__(message)
        self.message = message
        self.details = details


class DatabaseConnectionError(FinancialAppException):
    """Exception raised when database connection fails."""
    pass


class DatabaseOperationError(FinancialAppException):
    """Exception raised when database operation fails."""
    pass


class OCRProcessingError(FinancialAppException):
    """Exception raised when OCR processing fails."""
    pass


class InvalidDataError(FinancialAppException):
    """Exception raised when data validation fails."""
    pass


class FileNotFoundError(FinancialAppException):
    """Exception raised when a required file is not found."""
    pass


class ConfigurationError(FinancialAppException):
    """Exception raised when configuration is invalid."""
    pass
