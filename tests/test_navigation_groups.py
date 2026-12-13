"""Personal/admin menu scopes, permission changes and scoped unread counts."""
import re
import unittest

from sqlalchemy.orm import Session

from makerlab_pass.models import UserAccount
import test_chat as fixtures
import test_training as training_fixtures


class NavigationGroupsTest(unittest.TestCase):
    setUp = fixtures.ChatTest.setUp
    add_account = fixtures.ChatTest.add_account
    login = fixtures.ChatTest.login
    post = fixtures.ChatTest.post
    conversation = fixtures.ChatTest.conversation
    send = fixtures.ChatTest.send
    tickets = fixtures.ChatTest.tickets
    read = fixtures.ChatTest.read
    grant = training_fixtures.TrainingTest.grant

    def groups(self, page):
        return {key: re.findall(r'href="([^"]+)"', match.group(1)) if match else []
                for key in ('personal', 'admin')
                for match in [re.search(r'data-menu-'+key+r'>(.*?)</div>', page, re.S)]}

    def test_role_defaults_keep_personal_links_first_and_administration_permission_scoped(self):
        for role in ('participant', 'hiwi', 'staff', 'admin', 'system_admin'):
            self.login(self.add_account(role))
            page=self.client.get('/portal').text
            groups=self.groups(page)
            own_messages='/messages?scope=own' if role in {'hiwi','staff','admin','system_admin'} else '/messages'
            self.assertEqual(groups['personal'],['/portal','/training','/appointments','/certificates','/expiry','/attendance',own_messages])
            self.assertEqual('/admin/training' in groups['admin'],role in {'admin','system_admin'})
            self.assertEqual('/admin' in groups['admin'],role!='participant')
            for path in ('/expiry?scope=team','/attendance?scope=team','/messages?scope=team','/admin/certificates'):
                self.assertEqual(path in groups['admin'],role in ({'hiwi','staff','admin','system_admin'} if path == '/messages?scope=team' else {'staff','admin','system_admin'}))
            if groups['admin']:
                self.assertLess(page.index('data-menu-personal'),page.index('data-menu-admin'))
            else:
                self.assertNotIn('data-menu-admin',page)

    def test_current_menu_follows_the_actual_personal_or_team_scope(self):
        self.login()
        for path, target in (('/training','/training'),('/admin/training','/admin/training'),
                ('/admin/training/new','/admin/training'),('/admin/settings','/admin/settings'),
                ('/appointments','/appointments'),('/instruction-appointments','/instruction-appointments'),
                ('/expiry','/expiry'),('/expiry?scope=team','/expiry?scope=team'),
                ('/attendance','/attendance'),('/attendance?scope=team','/attendance?scope=team'),
                ('/messages?scope=own','/messages?scope=own'),('/messages','/messages?scope=team')):
            response=self.client.get(path)
            self.assertEqual(response.status_code,200,path)
            nav=re.search(r'<nav class="wrap account-nav".*?</nav>',response.text,re.S).group()
            self.assertEqual(re.findall(r'href="([^"]+)"[^>]* aria-current="page"',nav),[target],path)

    def test_delegated_and_revoked_permissions_update_navigation_in_existing_session(self):
        participant=self.add_account()
        self.grant('participant','training.manage',True)
        self.login(participant)
        self.assertEqual(self.groups(self.client.get('/portal').text)['admin'],['/admin/training'])
        self.assertEqual(self.client.get('/admin/training').status_code,200)
        self.grant('participant','training.manage',False)
        self.assertEqual(self.groups(self.client.get('/portal').text)['admin'],[])
        self.assertEqual(self.client.get('/admin/training').status_code,403)
        self.assertEqual(self.client.get('/expiry?scope=team').status_code,403)
        self.assertEqual(self.client.get('/attendance?scope=team').status_code,403)

    def test_own_and_team_unread_counts_stay_separate_through_reads(self):
        participant=self.add_account()
        self.participant=participant
        team_conversation=self.conversation(body='Participant asks the team')
        self.participant=self.admin_id
        own_conversation=self.conversation(body='Admin personal question')
        self.login(self.add_account('system_admin'))
        self.assertEqual(self.send(own_conversation,body='Reply to the admin personally').status_code,302)
        self.login()
        expected={'unread':2,'unread_own':1,'unread_team':1}
        self.assertEqual(self.client.get('/messages/unread').json,expected)
        page=self.client.get('/portal').text
        for group in ('personal','admin'):
            contents=re.search(r'data-menu-'+group+r'>(.*?)</div>',page,re.S).group(1)
            self.assertIn('data-count="1"',contents)
        own_page=self.client.get(f'/messages/{own_conversation}').text
        self.assertIn('href="/messages?scope=own" aria-label="Back to chats"',own_page)
        self.assertIn('href="/messages">Team inbox</a>',own_page)
        self.assertEqual(self.client.get('/messages/unread').json,expected)
        response=self.read(own_conversation,self.tickets(own_conversation))
        self.assertEqual(response.status_code,200)
        self.assertEqual((response.json['unread_own'],response.json['unread_team']),(0,1))
        response=self.read(team_conversation,self.tickets(team_conversation))
        self.assertEqual(response.status_code,200)
        self.assertEqual(self.client.get('/messages/unread').json,{'unread':0,'unread_own':0,'unread_team':0})

    def test_anonymous_pending_and_password_change_states_never_get_an_admin_row(self):
        page=self.client.get('/login').text
        self.assertNotIn('data-menu-admin',page)
        self.assertEqual(self.groups(page)['personal'],['/login','/register'])
        self.login(self.add_account('admin',status='pending'))
        self.assertNotIn('data-menu-admin',self.client.get('/portal').text)
        self.login()
        with Session(self.engine) as db:
            db.get(UserAccount,self.admin_id).must_change_password=True
            db.commit()
        response=self.client.get('/portal',follow_redirects=True)
        self.assertEqual(response.status_code,200)
        self.assertNotIn('data-menu-admin',response.text)
        self.assertEqual(len(self.groups(response.text)['personal']),1)

    def test_language_switch_translates_both_rows_without_changing_permissions(self):
        self.login()
        self.post('/profile/language',{'ui_language':'de'})
        page=self.client.get('/portal').text
        self.assertIn('>Persönlich</span>',page)
        self.assertIn('>Verwaltung</span>',page)
        self.assertIn('>Team-Postfach</span>',page)
        self.assertEqual(len(self.groups(page)['personal']),7)
        self.assertEqual(len(self.groups(page)['admin']),10)
