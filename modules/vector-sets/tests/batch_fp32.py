from test import TestCase, generate_random_vector
import struct
import redis


class BatchFP32(TestCase):
    def getname(self):
        return "VBATCH FP32 insert validation"

    def test(self):
        vec1 = struct.pack('4f', *generate_random_vector(4))
        vec2 = struct.pack('4f', *generate_random_vector(4))

        added = self.redis.execute_command(
            'VBATCH', self.test_key, 'FP32', 2,
            f'{self.test_key}:item:1', vec1,
            f'{self.test_key}:item:2', vec2, 'SETATTR', '{"source":"fp32"}',
            'NOQUANT'
        )
        assert added == 2, f"Expected 2 inserted items, got {added}"
        assert self.redis.execute_command('VCARD', self.test_key) == 2, "VCARD should match the batch size"

        bad_vec = struct.pack('3f', *generate_random_vector(3))
        try:
            self.redis.execute_command(
                'VBATCH', f'{self.test_key}:bad', 'FP32', 2,
                f'{self.test_key}:bad:1', vec1,
                f'{self.test_key}:bad:2', bad_vec
            )
            raise AssertionError("Mixed FP32 dimensions should fail")
        except redis.ResponseError as e:
            assert "same dimension" in str(e), f"Unexpected error for mismatched FP32 batch: {e}"
