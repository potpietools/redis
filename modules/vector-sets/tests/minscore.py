from test import TestCase
import redis


class MinScoreOption(TestCase):
    def getname(self):
        return "VSIM MINSCORE threshold search"

    def test(self):
        self.redis.execute_command('VADD', self.test_key, 'VALUES', '2', '1', '0', 'perfect')
        self.redis.execute_command('VADD', self.test_key, 'VALUES', '2', '0.8', '0.2', 'close')
        self.redis.execute_command('VADD', self.test_key, 'VALUES', '2', '0', '1', 'orthogonal')
        self.redis.execute_command('VADD', self.test_key, 'VALUES', '2', '-1', '0', 'opposite')

        result = self.redis.execute_command(
            'VSIM', self.test_key, 'VALUES', '2', '1', '0',
            'COUNT', 10, 'WITHSCORES', 'MINSCORE', '0.9'
        )
        items = [result[i].decode() for i in range(0, len(result), 2)]
        assert items == ['perfect', 'close'], f"MINSCORE 0.9 should keep the close matches, got {items}"

        result = self.redis.execute_command(
            'VSIM', self.test_key, 'VALUES', '2', '1', '0',
            'COUNT', 10, 'WITHSCORES', 'MINSCORE', '0.99'
        )
        items = [result[i].decode() for i in range(0, len(result), 2)]
        assert items == ['perfect'], f"MINSCORE 0.99 should keep only the exact match, got {items}"

        try:
            self.redis.execute_command(
                'VSIM', self.test_key, 'VALUES', '2', '1', '0',
                'EPSILON', '0.1', 'MINSCORE', '0.9'
            )
            raise AssertionError("EPSILON and MINSCORE should not be accepted together")
        except redis.ResponseError as e:
            assert "mutually exclusive" in str(e), f"Unexpected MINSCORE/EPSILON error: {e}"
