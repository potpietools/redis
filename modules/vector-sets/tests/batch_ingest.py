from test import TestCase


class BatchIngest(TestCase):
    def getname(self):
        return "VBATCH VALUES insert and update"

    def test(self):
        added = self.redis.execute_command(
            'VBATCH', self.test_key, 'VALUES', 3, 3,
            f'{self.test_key}:item:1', '1', '0', '0', 'SETATTR', '{"tag":"alpha"}',
            f'{self.test_key}:item:2', '0', '1', '0',
            f'{self.test_key}:item:3', '0', '0', '1',
        )
        assert added == 3, f"Expected 3 inserted items, got {added}"
        assert self.redis.execute_command('VCARD', self.test_key) == 3, "VCARD should be 3 after first batch"

        attrs = self.redis.execute_command('VGETATTR', self.test_key, f'{self.test_key}:item:1')
        assert attrs.decode() == '{"tag":"alpha"}', "VBATCH SETATTR should persist attributes"

        added = self.redis.execute_command(
            'VBATCH', self.test_key, 'VALUES', 3, 2,
            f'{self.test_key}:item:2', '1', '0', '0',
            f'{self.test_key}:item:4', '0', '1', '1', 'SETATTR', '{"tag":"beta"}',
        )
        assert added == 1, f"Expected 1 newly added item after update batch, got {added}"
        assert self.redis.execute_command('VCARD', self.test_key) == 4, "VCARD should be 4 after update batch"

        # Item 2 should now be the closest match to the first basis vector.
        result = self.redis.execute_command(
            'VSIM', self.test_key, 'VALUES', 3, '1', '0', '0',
            'COUNT', 3, 'WITHSCORES'
        )
        items = [result[i].decode() for i in range(0, len(result), 2)]
        assert f'{self.test_key}:item:2' in items, "Updated item should still be returned for the matching query"
