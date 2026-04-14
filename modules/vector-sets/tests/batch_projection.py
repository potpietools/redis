from test import TestCase
import redis


class BatchProjection(TestCase):
    def getname(self):
        return "VBATCH REDUCE projection support"

    def test(self):
        added = self.redis.execute_command(
            'VBATCH', self.test_key, 'REDUCE', 2, 'VALUES', 4, 3,
            f'{self.test_key}:item:1', '1', '0', '0', '0',
            f'{self.test_key}:item:2', '0', '1', '0', '0',
            f'{self.test_key}:item:3', '0', '0', '1', '0',
        )
        assert added == 3, f"Expected 3 projected inserts, got {added}"
        assert self.redis.execute_command('VDIM', self.test_key) == 2, "Projected batch should reduce the stored dimension"

        result = self.redis.execute_command(
            'VSIM', self.test_key, 'VALUES', 4, '1', '0', '0', '0',
            'COUNT', 1
        )
        assert len(result) == 1, "Projected set should still accept original-dimension queries"

        try:
            self.redis.execute_command(
                'VBATCH', self.test_key, 'VALUES', 4, 1,
                f'{self.test_key}:item:4', '0', '0', '0', '1'
            )
            raise AssertionError("Projected sets should require REDUCE on batched inserts")
        except redis.ResponseError as e:
            assert "dimension mismatch" in str(e).lower(), f"Unexpected REDUCE compatibility error: {e}"
