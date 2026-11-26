#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

import cv2
import numpy as np
from PIL import Image
import pytesseract

from core.config import ocr_config
from core.exceptions import OCRProcessingError


class OCRService:
    """Service for OCR processing of invoices."""
    
    def __init__(self):
        # Configure tesseract path if specified
        if ocr_config.TESSERACT_CMD:
            pytesseract.pytesseract.tesseract_cmd = ocr_config.TESSERACT_CMD
    
    def preprocess_image(self, image_path: str) -> np.ndarray:
        """Preprocess image for better OCR results."""
        try:
            # Read image
            img = cv2.imread(image_path)
            if img is None:
                raise OCRProcessingError(f"Could not read image: {image_path}")
            
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Apply threshold
            _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Denoise
            denoised = cv2.medianBlur(thresh, 3)
            
            return denoised
        except Exception as e:
            raise OCRProcessingError(f"Error preprocessing image: {str(e)}")
    
    def extract_text(self, image_path: str) -> str:
        """Extract text from image using OCR."""
        try:
            # Preprocess image
            processed_img = self.preprocess_image(image_path)
            
            # Configure tesseract
            config = '--oem 3 --psm 6'
            
            # Extract text
            text = pytesseract.image_to_string(
                processed_img,
                lang=ocr_config.OCR_LANG,
                config=config
            )
            
            return text
        except Exception as e:
            raise OCRProcessingError(f"Error extracting text: {str(e)}")
    
    def parse_invoice_data(self, text: str) -> Dict[str, Any]:
        """Parse invoice data from extracted text."""
        data: Dict[str, Any] = {
            'monto_total': None,
            'iva': None,
            'exento': None,
            'base_imponible': None,
            'empresa_emisora': None,
            'fecha_factura': None,
            'numero_factura': None,
            'rfc_emisor': None,
            'conceptos_extraidos': text,
            'confianza_ocr': 0.0
        }
        
        try:
            # Extract total amount (look for patterns like TOTAL, IMPORTE TOTAL, $)
            total_patterns = [
                r'(?:IMPORTE\s+TOTAL|MONTO\s+TOTAL|\bTOTAL\b)[^\d]*([\d\.,]+)',
                r'([\d\.,]+)[^\d]*(?:TOTAL|PAGO\s+TOTAL)',
                r'\$[\s]*([\d\.,]+)',
            ]
            for pattern in total_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    try:
                        amount = self._parse_amount(match.group(1))
                        if amount and amount > 0:
                            data['monto_total'] = amount
                            break
                    except ValueError:
                        continue
            
            # Extract IVA
            iva_patterns = [
                r'(?:IVA|I\.V\.A\.|IMPUESTO\s+AL\s+VALOR\s+AGREGADO)[^\d]*([\d\.,]+)',
            ]
            for pattern in iva_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    try:
                        data['iva'] = self._parse_amount(match.group(1))
                        break
                    except ValueError:
                        continue
            
            # Extract exempt amount (Venezuela: some items are tax-exempt)
            exento_patterns = [
                r'(?:EXENTO|EXENTA|MONTO\s+EXENTO)[^\d]*([\d\.,]+)',
            ]
            for pattern in exento_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    try:
                        data['exento'] = self._parse_amount(match.group(1))
                        break
                    except ValueError:
                        continue

            # Extract RFC
            rfc_pattern = r'RFC[:\s]*([A-Z&Ñ]{3,4}\d{6}[A-Z0-9]{3})'
            match = re.search(rfc_pattern, text, re.IGNORECASE)
            if match:
                data['rfc_emisor'] = match.group(1).upper()
            
            # Extract invoice number
            folio_patterns = [
                r'(?:FOLIO|FACTURA\s+NO\.?|NO\.?\s*FACTURA)[^\w]*([A-Z0-9\-]+)',
                r'(?:SERIE|FOLIO\s*FISCAL)[^\w]*([A-Z0-9\-]+)',
            ]
            for pattern in folio_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    data['numero_factura'] = match.group(1).upper()
                    break
            
            # Extract date
            date_patterns = [
                r'(\d{2}/\d{2}/\d{4})',
                r'(\d{4}-\d{2}-\d{2})',
                r'(\d{2}-\d{2}-\d{4})',
            ]
            for pattern in date_patterns:
                match = re.search(pattern, text)
                if match:
                    try:
                        date_str = match.group(1)
                        # Try to parse
                        for fmt in ['%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y']:
                            try:
                                parsed_date = datetime.strptime(date_str, fmt).date()
                                data['fecha_factura'] = parsed_date
                                break
                            except ValueError:
                                continue
                        if data['fecha_factura']:
                            break
                    except Exception:
                        continue
            
            # Calculate base imponible if we have total, IVA and exempt amount
            if data['monto_total'] and data['iva']:
                base = (
                    float(data['monto_total'])
                    - float(data['iva'])
                    - float(data['exento'] or 0)
                )
                if base >= 0:
                    data['base_imponible'] = round(base, 2)
            
            data['confianza_ocr'] = 0.7  # Default confidence
            
            return data
        except Exception as e:
            raise OCRProcessingError(f"Error parsing invoice data: {str(e)}")
    
    def _parse_amount(self, amount_str: str) -> Optional[float]:
        """Parse amount string to float."""
        # Remove currency symbols and spaces
        amount_str = re.sub(r'[^\d.,]', '', amount_str)
        # Handle different decimal separators
        if ',' in amount_str and '.' in amount_str:
            # Assume format like 1,000.00 or 1.000,00
            if amount_str.rfind(',') > amount_str.rfind('.'):
                # European format: 1.000,00
                amount_str = amount_str.replace('.', '').replace(',', '.')
            else:
                # US format: 1,000.00
                amount_str = amount_str.replace(',', '')
        elif ',' in amount_str:
            # Could be decimal separator
            amount_str = amount_str.replace(',', '.')
        try:
            return round(float(amount_str), 2)
        except ValueError:
            return None
    
    def process_invoice(self, image_path: str) -> Dict[str, Any]:
        """Complete invoice processing pipeline."""
        if not os.path.exists(image_path):
            raise OCRProcessingError(f"Image file not found: {image_path}")
        
        # Extract text
        text = self.extract_text(image_path)
        
        # Parse data
        data = self.parse_invoice_data(text)
        data['ruta_imagen'] = image_path
        
        return data
