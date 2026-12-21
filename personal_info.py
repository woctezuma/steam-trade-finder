# The code shown below is an excerpt from:
#   https://github.com/woctezuma/steam-market/blob/master/personal_info.py

# Reference: https://www.blakeporterneuro.com/learning-python-project-3-scrapping-data-from-steams-community-market/

import json
from typing import Any, Dict, List, Optional


def get_steam_cookie_file_name() -> str:
    steam_cookie_file_name = 'personal_info.json'

    return steam_cookie_file_name


def load_steam_cookie_from_disk(
    file_name_with_personal_info: Optional[str] = None,
) -> Dict[str, str]:
    if file_name_with_personal_info is None:
        file_name_with_personal_info = get_steam_cookie_file_name()

    try:
        with open(file_name_with_personal_info) as f:
            cookie: Dict[str, str] = json.load(f)
    except FileNotFoundError:
        cookie = {}

    return cookie


def save_steam_cookie_to_disk(
    cookie: Dict[str, str],
    file_name_with_personal_info: Optional[str] = None,
) -> bool:
    if file_name_with_personal_info is None:
        file_name_with_personal_info = get_steam_cookie_file_name()

    is_cookie_to_be_saved = bool(cookie is not None and len(cookie) > 0)

    if is_cookie_to_be_saved:
        with open(file_name_with_personal_info, 'w') as f:
            json.dump(cookie, f)

    return is_cookie_to_be_saved


def mask_cookie_value(value: str) -> str:
    if len(value) <= 8:
        return '***'

    return f'{value[:4]}...{value[-4:]}'


def get_cookie_dict(verbose: bool = False) -> Dict[str, str]:
    cookie = load_steam_cookie_from_disk()

    if verbose:
        for field in cookie:
            print(f'{field}: {mask_cookie_value(cookie[field])}')

    return cookie


def update_cookie_dict(
    original_cookie: Dict[str, str],
    dict_with_new_values: Dict[str, str],
    verbose: bool = False,
) -> Dict[str, str]:
    cookie = original_cookie

    for field in dict_with_new_values:
        current_value = cookie[field]
        new_value = dict_with_new_values[field]

        if new_value != current_value:
            print(
                'Updating value for cookie field {} from {} to {}.'.format(
                    field,
                    mask_cookie_value(current_value),
                    mask_cookie_value(new_value),
                ),
            )
            cookie[field] = new_value

    if verbose:
        for field in cookie:
            print(f'{field}: {mask_cookie_value(cookie[field])}')

    return cookie


def update_and_save_cookie_to_disk_if_values_changed(
    cookie: Dict[str, str],
    dict_with_new_values: Dict[str, str],
    fields: Optional[List[str]] = None,
    file_name_with_personal_info: Optional[str] = None,
    verbose: bool = False,
) -> Dict[str, str]:
    if fields is None:
        fields = ['steamLoginSecure', 'sessionid']

    relevant_fields = set(fields)
    relevant_fields = relevant_fields.intersection(cookie.keys())
    relevant_fields = relevant_fields.intersection(dict_with_new_values.keys())

    is_cookie_to_be_updated = any(
        [dict_with_new_values[field] != cookie[field] for field in relevant_fields],
    )

    if is_cookie_to_be_updated:
        cookie = update_cookie_dict(
            original_cookie=cookie,
            dict_with_new_values=dict_with_new_values,
            verbose=verbose,
        )

        is_cookie_to_be_saved = save_steam_cookie_to_disk(
            cookie=cookie,
            file_name_with_personal_info=file_name_with_personal_info,
        )

    return cookie


def main() -> bool:
    cookie = get_cookie_dict(verbose=True)

    return True


if __name__ == '__main__':
    main()
