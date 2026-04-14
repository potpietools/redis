from test import TestCase, generate_random_vector
import struct

class BasicCommands(TestCase):
    def getname(self):
        return "VADD, VBATCH, VDIM, VCARD basic usage"

    def test(self):
        # Test VADD
        vec = generate_random_vector(4)
        vec_bytes = struct.pack('4f', *vec)
        result = self.redis.execute_command('VADD', self.test_key, 'FP32', vec_bytes, f'{self.test_key}:item:1')
        assert result == 1, "VADD should return 1 for first item"

        # Test VDIM
        dim = self.redis.execute_command('VDIM', self.test_key)
        assert dim == 4, f"VDIM should return 4, got {dim}"

        # Test VCARD
        card = self.redis.execute_command('VCARD', self.test_key)
        assert card == 1, f"VCARD should return 1, got {card}"

        # Test VBATCH on the same key
        result = self.redis.execute_command(
            'VBATCH', self.test_key, 'VALUES', 4, 2,
            f'{self.test_key}:item:2', '0', '1', '0', '0',
            f'{self.test_key}:item:3', '0', '0', '1', '0'
        )
        assert result == 2, f"VBATCH should return 2 for two new items, got {result}"

        card = self.redis.execute_command('VCARD', self.test_key)
        assert card == 3, f"VCARD should return 3 after VBATCH, got {card}"
