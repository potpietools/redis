from test import TestCase


class VInfoDetail(TestCase):
    def getname(self):
        return "VINFO DETAIL diagnostics"

    def test(self):
        self.redis.execute_command(
            'VBATCH', self.test_key, 'VALUES', 3, 3,
            f'{self.test_key}:item:1', '1', '0', '0', 'SETATTR', '{"kind":"a"}',
            f'{self.test_key}:item:2', '0', '1', '0',
            f'{self.test_key}:item:3', '0', '0', '1', 'SETATTR', '{"kind":"b"}',
        )

        info = self.redis3.execute_command('VINFO', self.test_key, 'DETAIL')
        assert isinstance(info, dict), f"RESP3 VINFO DETAIL should return a map, got {type(info)}"

        assert info[b'size'] == 3, f"Expected size=3, got {info[b'size']}"
        assert info[b'attributes-count'] == 2, f"Expected 2 attributed nodes, got {info[b'attributes-count']}"
        assert info[b'projection-enabled'] is False, "Projection should be disabled for this set"
        assert info[b'bytes-per-vector'] > 0, "Detailed info should expose the vector byte size"
        assert info[b'estimated-vector-bytes'] >= info[b'bytes-per-vector'], "Estimated vector bytes should scale with set size"

        search_defaults = info[b'search-defaults']
        assert search_defaults[b'build-ef'] >= 1, "Detailed info should expose build EF"
        assert search_defaults[b'search-ef'] >= 1, "Detailed info should expose search EF"

        graph_stats = info[b'graph-stats']
        assert graph_stats[b'total-links'] >= 0, "Graph stats should expose total link count"
        assert graph_stats[b'undirected-edges'] >= 0, "Graph stats should expose undirected edge count"
        assert graph_stats[b'max-layer0-degree'] >= 0, "Graph stats should expose the max layer-0 degree"

        histogram = graph_stats[b'level-histogram']
        level_zero = histogram.get(0, histogram.get(b'0'))
        assert level_zero is not None and level_zero >= 1, "Histogram should include layer zero nodes"
