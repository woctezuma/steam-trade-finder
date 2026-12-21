import json
import os
import tempfile
import unittest
from unittest.mock import patch

import data_utils
import display_results
import download_bot_listing
import inventory_utils
import personal_info
import trade_finder
import utils


class TestPersonalInfoMethods(unittest.TestCase):
    def test_main(self):
        assert personal_info.main()

    def test_get_steam_cookie_file_name(self):
        assert personal_info.get_steam_cookie_file_name() == 'personal_info.json'

    def test_load_steam_cookie_from_disk_missing_file(self):
        cookie = personal_info.load_steam_cookie_from_disk(
            'nonexistent_file_xyz.json',
        )
        assert cookie == {}

    def test_save_and_load_cookie(self):
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.json',
            delete=False,
        ) as f:
            temp_name = f.name
        try:
            cookie = {'sessionid': 'abc123', 'steamLoginSecure': 'xyz'}
            assert personal_info.save_steam_cookie_to_disk(cookie, temp_name)
            loaded = personal_info.load_steam_cookie_from_disk(temp_name)
            assert loaded == cookie
        finally:
            os.unlink(temp_name)

    def test_update_cookie_dict(self):
        original = {'sessionid': 'old', 'steamLoginSecure': 'same'}
        new = {'sessionid': 'new', 'steamLoginSecure': 'same'}
        result = personal_info.update_cookie_dict(original, new)
        assert result['sessionid'] == 'new'
        assert result['steamLoginSecure'] == 'same'

    def test_mask_cookie_value(self):
        assert personal_info.mask_cookie_value('abc') == '***'
        masked = personal_info.mask_cookie_value('supersecrettokenvalue')
        assert 'supersecrettokenvalue' not in masked
        assert masked == 'supe...alue'

    def test_update_cookie_dict_does_not_leak_secrets(self):
        original = {'sessionid': 'oldsecretvalue123'}
        new = {'sessionid': 'newsecretvalue456'}
        with patch('builtins.print') as mock_print:
            personal_info.update_cookie_dict(original, new, verbose=True)
        printed = ' '.join(
            str(call.args) for call in mock_print.call_args_list
        )
        assert 'oldsecretvalue123' not in printed
        assert 'newsecretvalue456' not in printed

    def test_get_cookie_dict_does_not_leak_secrets(self):
        cookie = {'steamLoginSecure': 'topsecretvalue789'}
        with patch.object(
            personal_info,
            'load_steam_cookie_from_disk',
            return_value=cookie,
        ), patch('builtins.print') as mock_print:
            personal_info.get_cookie_dict(verbose=True)
        printed = ' '.join(
            str(call.args) for call in mock_print.call_args_list
        )
        assert 'topsecretvalue789' not in printed


class TestUtilsMethods(unittest.TestCase):
    def test_main(self):
        assert utils.main()

    def test_get_data_folder(self):
        folder = utils.get_data_folder()
        assert folder == 'data/'
        assert os.path.isdir(folder)

    def test_get_current_day_as_str(self):
        day = utils.get_current_day_as_str()
        assert len(day) == 10
        assert day[4] == '-'

    def test_save_and_load_disk(self):
        data = {'key': 'value', 'num': 42}
        base_name = 'test_roundtrip.json'
        try:
            utils.save_to_disk(data, base_file_name=base_name)
            loaded = utils.load_from_disk(base_file_name=base_name)
            assert loaded == data
        finally:
            path = utils.get_data_folder() + base_name
            if os.path.exists(path):
                os.unlink(path)


class TestInventoryUtilsMethods(unittest.TestCase):
    def test_main(self):
        assert inventory_utils.main()

    def test_get_my_steam_profile_id(self):
        assert inventory_utils.get_my_steam_profile_id() == '76561198028705366'

    def test_get_steam_inventory_url(self):
        url = inventory_utils.get_steam_inventory_url(profile_id='12345')
        assert '12345' in url
        assert '753' in url
        assert '6' in url

    def test_get_steam_inventory_file_name(self):
        name = inventory_utils.get_steam_inventory_file_name('12345')
        assert 'inventory_12345.json' in name

    def test_is_inventory_cache_fresh_missing_file(self):
        assert not inventory_utils.is_inventory_cache_fresh('nonexistent_xyz')

    def test_get_request_headers(self):
        headers = inventory_utils.get_request_headers()
        assert 'User-Agent' in headers
        assert 'Origin' in headers


class TestDownloadBotListingMethods(unittest.TestCase):
    def test_main(self):
        assert download_bot_listing.main()

    def test_get_bot_listing_url(self):
        assert 'asf.justarchi.net' in download_bot_listing.get_bot_listing_url()

    def test_get_trade_offer_url(self):
        url = download_bot_listing.get_trade_offer_url(partner='123', token='abc')
        assert 'partner=123' in url
        assert 'token=abc' in url
        assert url.startswith('https://steamcommunity.com/tradeoffer/new')

    def test_remove_prefix_from_str(self):
        assert (
            download_bot_listing.remove_prefix_from_str('hello world', 'hello')
            == ' world'
        )
        assert download_bot_listing.remove_prefix_from_str('world', 'hello') == 'world'

    def test_parse_bot_listing(self):
        html = '''
        <html><body>
        <a href="https://steamcommunity.com/tradeoffer/new?partner=111&token=tok1">offer</a>
        <a href="https://www.steamtradematcher.com/tools/specscan/76561198000000001">scan</a>
        <a href="https://steamcommunity.com/tradeoffer/new?partner=222&token=tok2">offer</a>
        <a href="https://www.steamtradematcher.com/tools/specscan/76561198000000002">scan</a>
        </body></html>
        '''
        result = download_bot_listing.parse_bot_listing(html)
        assert len(result) == 2
        assert result['76561198000000001']['partner'] == '111'
        assert result['76561198000000001']['token'] == 'tok1'
        assert result['76561198000000002']['partner'] == '222'
        assert result['76561198000000002']['token'] == 'tok2'

    def test_load_bot_listing_from_disk_missing(self):
        result = download_bot_listing.load_bot_listing_from_disk(
            'nonexistent_bots_xyz.json',
        )
        assert result == {}

    def test_overwrite_trade_offers(self):
        original = {'1': {'partner': 'a', 'token': 'b'}}
        latest = {'2': {'partner': 'c', 'token': 'd'}}
        result = download_bot_listing.overwrite_trade_offers(original, latest)
        assert '1' in result
        assert '2' in result

    def test_download_with_retry_success(self):
        with patch('download_bot_listing.requests.get') as mock_get:
            mock_resp = unittest.mock.Mock()
            mock_resp.status_code = 200
            mock_get.return_value = mock_resp
            result = download_bot_listing.download_with_retry('http://example.com')
            assert result is not None

    def test_download_with_retry_failure(self):
        with patch('download_bot_listing.requests.get') as mock_get:
            mock_get.side_effect = download_bot_listing.requests.RequestException(
                'fail',
            )
            with patch('download_bot_listing.time.sleep'):
                result = download_bot_listing.download_with_retry('http://example.com')
            assert result is None


class TestTradeFinderMethods(unittest.TestCase):
    def test_main(self):
        assert trade_finder.main(self_test=True)

    def test_parse_args_defaults(self):
        with patch('sys.argv', ['trade_finder.py']):
            args = trade_finder.parse_args()
            assert args.app_ids is None
            assert args.max_inventory_size is None
            assert args.self_test is False

    def test_parse_args_custom(self):
        with patch(
            'sys.argv',
            [
                'trade_finder.py',
                '--app-ids',
                '448720',
                '270010',
                '--max-inventory-size',
                '10000',
                '--self-test',
            ],
        ):
            args = trade_finder.parse_args()
            assert args.app_ids == [448720, 270010]
            assert args.max_inventory_size == 10000
            assert args.self_test is True


class TestDataUtilsMethods(unittest.TestCase):
    def test_main(self):
        assert data_utils.main()

    def test_get_hard_coded_market_dict(self):
        d = data_utils.get_hard_coded_market_dict()
        assert isinstance(d, dict)
        assert len(d) > 0
        assert '448720' in d
        assert d['448720'] == 'Puzzle Box'

    def test_sort_dict_by_value(self):
        d = {'b': 'z', 'a': 'a', 'c': 'm'}
        sorted_d = data_utils.sort_dict_by_value(d)
        keys = list(sorted_d.keys())
        assert keys == ['a', 'c', 'b']

    def test_get_my_profile_id(self):
        assert data_utils.get_my_profile_id() == '76561198028705366'


class TestDisplayResultsMethods(unittest.TestCase):
    def test_main(self):
        assert display_results.main()

    def test_get_steam_card_exchange_url(self):
        url = display_results.get_steam_card_exchange_url(448720)
        assert '448720' in url
        assert 'steamcardexchange.net' in url

    def test_get_profile_url(self):
        url = display_results.get_profile_url('12345')
        assert '12345' in url
        assert 'steamcommunity.com' in url

    def test_get_user_markdown(self):
        md = display_results.get_user_markdown('12345')
        assert 'userID=12345' in md
        assert md.startswith('[userID=')

    def test_get_offer_markdown(self):
        trade_offers = {
            '12345': {'partner': '999', 'token': 'tok'},
        }
        md = display_results.get_offer_markdown('12345', trade_offers=trade_offers)
        assert 'offer' in md
        assert 'partner=999' in md

    def test_display_results_with_markdown(self):
        results = {'448720': [76561197973009892]}
        trade_offers = {
            '76561197973009892': {'partner': '111', 'token': 'abc'},
        }
        display_results.display_results_with_markdown(
            results,
            trade_offers=trade_offers,
            blacklisted_profile_ids=[],
        )


if __name__ == '__main__':
    unittest.main()
