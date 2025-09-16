{
    'name': 'Portal Discussions',
    'version': '18.0.1.0.0',
    'summary': 'Portal interface for discussion channels',
    'description': """
        Portal Discussions
        ==================
        
        This module provides a portal interface for users to view and access 
        their discussion channels from the employee portal.
    """,
    'category': 'Website/Portal',
    'author': 'Ahosan',
    'website': 'https://metamorphosis.com.bd',
    'depends': [
        'portal',
        'mail',
        'website',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/portal_discussion_view.xml'
    ],
    'assets': {
        'web.assets_frontend': [
            '/meta_portal_discussion_channel/static/src/css/portal_discussions.css',
        ],
    },
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'LGPL-3',
}