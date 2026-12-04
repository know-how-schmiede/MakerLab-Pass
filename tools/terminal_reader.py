"""mTLS reader/button adapter. stdin JSON events: {"uid":"…"} or {"action":"in"/"out"}."""
import argparse
import json
from pathlib import Path
import ssl
import sys
import time
import tomllib
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import URLError
from uuid import uuid4


class Reader:
    def __init__(self, config):
        url = urlsplit(config['terminal_url'])
        if url.scheme != 'https' or not url.hostname or url.username or url.password or url.path or url.query or url.fragment:
            raise ValueError('Use the explicit terminal HTTPS origin')
        self.url = config['terminal_url']
        self.context = ssl.create_default_context(cafile=config['ca_bundle'])
        self.context.load_cert_chain(config['client_certificate'], config['client_key'])
        self.nonce, self.expires = None, 0

    def call(self, endpoint, body):
        data=json.dumps(body).encode()
        # Retry the identical scan/action only. Never replay stored events later.
        for attempt in range(2):
            try:
                request=Request(self.url+endpoint,data=data,headers={'Content-Type':'application/json','X-MakerLab-Reader':'1'})
                with urlopen(request,context=self.context,timeout=5) as response:
                    return json.loads(response.read(65536))
            except (OSError,URLError,ValueError):
                if attempt:
                    raise ValueError('Terminal request failed; no local confirmation') from None

    def event(self, event):
        if set(event)=={'uid'} and isinstance(event['uid'],str):
            self.nonce,self.expires=None,0
            result=self.call('/api/scan',{'uid':event['uid'],'request_id':str(uuid4())})
            self.nonce,self.expires=result['scan_nonce'],result['expires_at']
            return 'Card read; choose Kommen or Gehen.'
        if set(event)=={'action'} and event['action'] in {'in','out'}:
            if not self.nonce or self.expires<=time.time():
                raise ValueError('Scan a card before choosing a direction')
            result=self.call('/api/reader-action',{'scan_nonce':self.nonce,'action':event['action']})
            return result['message']
        raise ValueError('Expected one UID event or an explicit in/out button event')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',required=True)
    args=parser.parse_args()
    with open(args.config,'rb') as source:config=tomllib.load(source)
    reader=Reader(config)
    for line in sys.stdin:
        try:
            if len(line)>1024:
                raise ValueError('Reader event too large')
            event=json.loads(line)
            if not isinstance(event,dict):
                raise ValueError('Expected a JSON event')
            print(reader.event(event),flush=True)
        except (ValueError,KeyError,TypeError):
            print('Event rejected or connection unavailable. No booking is confirmed; rescan the card.',flush=True)


if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError):
        sys.exit('Reader configuration failed. Check HTTPS, CA and local client certificate/key files.')
