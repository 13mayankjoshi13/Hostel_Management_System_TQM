"""Batch 111: Emergency SOS, parent-Warden messages and QR outing gate."""
import unittest
from unittest.mock import patch
from app.services import safety_service, parent_message_service, outing_service
from app.utils.validation import ValidationError

class Batch111ValidationTests(unittest.TestCase):
    def test_sos_type_allowlist(self):
        self.assertIn('Medical', safety_service.TYPES)
        self.assertIn('Security', safety_service.TYPES)

    def test_parent_message_rejects_blank(self):
        with patch.object(parent_message_service, '_student_id', return_value=12), \
             patch('app.services.parent_message_service.session.get_role', return_value='Parent'):
            with self.assertRaises(ValidationError):
                parent_message_service.send_message('   ')

    def test_parent_message_length_limit(self):
        with patch.object(parent_message_service, '_student_id', return_value=12), \
             patch('app.services.parent_message_service.session.get_role', return_value='Parent'), \
             patch.object(parent_message_service, '_rows', return_value=[{'1': 1}]):
            with self.assertRaises(ValidationError):
                parent_message_service.send_message('x' * 1001)

    def test_qr_token_validation(self):
        with patch('app.services.outing_service._security'):
            with self.assertRaises(ValidationError):
                outing_service.find_qr('short')

if __name__ == '__main__': unittest.main()
