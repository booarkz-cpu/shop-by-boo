import {createHmac} from 'node:crypto';

// Only the second loopback server uses this test key. It is not a Bot API credential.
export const miniAppKey = 'miniapp-browser-fixture';
export const miniAppOrigin = 'http://127.0.0.1:8778';

export function signedLaunch(ageSeconds = 0, id = 71009) {
  const values = new URLSearchParams({
    auth_date: String(Math.floor(Date.now() / 1000) - ageSeconds),
    query_id: 'browser-test',
    user: JSON.stringify({id, username: 'miniapp_browser', first_name: 'Люси & Co'}),
  });
  const check = Array.from(values, ([name, value]) => name + '=' + value).join('\n');
  const secret = createHmac('sha256', 'WebAppData').update(miniAppKey).digest();
  values.set('hash', createHmac('sha256', secret).update(check).digest('hex'));
  return values.toString();
}
