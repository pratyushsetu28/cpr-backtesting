"""Start the CPR batch after a local Kite Connect login."""
import getpass
import webbrowser
from urllib.parse import parse_qs, urlparse

from kiteconnect import KiteConnect

import cpr_batch


def main():
    key = getpass.getpass('Kite API key: ').strip()
    secret = getpass.getpass('Kite API secret: ').strip()
    kite = KiteConnect(api_key=key)
    webbrowser.open(kite.login_url())
    print('Complete the Kite login in your browser. Copy the redirected URL or request token.')
    value = getpass.getpass('Redirected URL or request token: ').strip()
    token = parse_qs(urlparse(value).query).get('request_token', [value])[0]
    session = kite.generate_session(token, api_secret=secret)
    kite.set_access_token(session['access_token'])
    cpr_batch.main(kite)


if __name__ == '__main__':
    main()
