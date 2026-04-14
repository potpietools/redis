from test import TestCase
import redis as redis_module


class VSIMPrefixTaginFilter(TestCase):
    def getname(self):
        return "VSIM PREFIX and TAGIN hybrid filters"

    def test(self):
        k = self.test_key
        r = self.redis

        r.execute_command(
            'VADD', k, 'VALUES', 3, 1, 0, 0, 'billing:1',
            'SETATTR', '{"tenant":"acme","plan":"premium"}')
        r.execute_command(
            'VADD', k, 'VALUES', 3, 1, 0.01, 0, 'billing:2',
            'SETATTR', '{"tenant":"acme","plan":"standard"}')
        r.execute_command(
            'VADD', k, 'VALUES', 3, 1, 0, 0, 'other:1',
            'SETATTR', '{"tenant":"other","plan":"premium"}')
        r.execute_command(
            'VADD', k, 'VALUES', 3, 0.9, 0.1, 0, 'billing:3',
            'SETATTR', '{"tenant":"acme","roles":["read","admin"]}')

        base = ['VSIM', k, 'VALUES', 3, 1, 0, 0, 'COUNT', 10, 'NOTHREAD']

        def names(resp):
            out = []
            for x in resp:
                if isinstance(x, bytes):
                    out.append(x.decode())
                elif isinstance(x, str):
                    out.append(x)
            return out

        # PREFIX: only element ids starting with billing:
        res = r.execute_command(*(base + ['PREFIX', 'billing:']))
        got = set(names(res))
        assert got == {'billing:1', 'billing:2', 'billing:3'}, got

        # TAGIN on string field: plan premium
        res = r.execute_command(*(base + ['TAGIN', 'plan', 'premium']))
        got = set(names(res))
        assert got == {'billing:1', 'other:1'}, got

        # TAGIN on JSON array: any of roles read, admin
        res = r.execute_command(*(base + ['TAGIN', 'roles', 'read', 'write']))
        got = set(names(res))
        assert got == {'billing:3'}, got

        # PREFIX + TAGIN (AND)
        res = r.execute_command(
            *(base + ['PREFIX', 'billing:', 'TAGIN', 'plan', 'premium']))
        got = set(names(res))
        assert got == {'billing:1'}, got

        # FILTER + PREFIX
        res = r.execute_command(
            *(base + ['FILTER', '.tenant == "acme"', 'PREFIX', 'billing:']))
        got = set(names(res))
        assert got == {'billing:1', 'billing:2', 'billing:3'}, got

        # Leading dot on TAGIN field (same as FILTER selectors)
        res = r.execute_command(*(base + ['TAGIN', '.plan', 'standard']))
        got = set(names(res))
        assert got == {'billing:2'}, got

        # Invalid: TAGIN with no tags
        try:
            r.execute_command(*(base + ['TAGIN', 'plan']))
            assert False, 'expected error'
        except redis_module.exceptions.ResponseError as e:
            assert 'TAGIN' in str(e)
