import io,json,unittest
from unittest.mock import patch
from server import Portal

class Test(unittest.TestCase):
    def setUp(self):
        self.mail=[]
        self.app=Portal('https://lab.test',b'x'*32,':memory:',lambda a,c:self.mail.append(c),'<header>private</header>')
        self.addCleanup(self.app.db.close)
    def request(self,op='',code='',cookie='',origin='https://lab.test'):
        raw=json.dumps(dict(email='student@example.test',code=code)).encode()
        e=dict(PATH_INFO='/auth/'+op if op else '/',REQUEST_METHOD='POST' if op else 'GET',HTTP_HOST='lab.test',HTTP_ORIGIN=origin,HTTP_COOKIE=cookie,CONTENT_LENGTH=str(len(raw)),CONTENT_TYPE='application/json')
        e['wsgi.input']=io.BytesIO(raw)
        def start(s,h):self.status=int(s.split()[0]);self.header=dict(h)
        return b''.join(self.app(e,start))
    def test_account(self):
        self.assertNotIn(b'<header>private',self.request())
        self.assertEqual(self.request('send'),b'{}')
        self.request('send');self.assertEqual(self.status,429)
        self.request('verify',self.mail[0])
        cookie=self.header['Set-Cookie']
        self.assertIn('Secure',cookie)
        self.assertIn('HttpOnly',cookie)
        cookie=cookie.split(';')[0]
        self.assertIn(b'<header>private',self.request(cookie=cookie))
        self.request('verify',self.mail[0]);self.assertEqual(self.status,400)
        self.assertNotIn('student',str(self.app.db.execute('select * from accounts').fetchall()))
        self.request('delete',cookie=cookie,origin='https://example.org');self.assertEqual(self.status,403)
        self.request('delete',cookie=cookie)
        self.assertEqual(self.app.db.execute('select count(*) from accounts').fetchone()[0],0)
        self.assertNotIn(b'<header>private',self.request(cookie=cookie))
    def test_expiry(self):
        self.request('send')
        with patch('server.time.time',return_value=10**11):
            self.request('verify',self.mail[0]);self.assertEqual(self.status,400)
    def test_attempts(self):
        self.request('send')
        for i in range(5):self.request('verify','wrong')
        self.request('verify',self.mail[0]);self.assertEqual(self.status,400)
if __name__=='__main__':unittest.main()
