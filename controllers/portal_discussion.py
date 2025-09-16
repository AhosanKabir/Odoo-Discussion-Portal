from odoo import http
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal #type:ignore
from odoo.tools import groupby as groupbyelem
from odoo.osv.expression import OR
from collections import OrderedDict
from operator import itemgetter

import logging
_logger = logging.getLogger(__name__)

class DiscussionPortal(CustomerPortal):
    
    def _prepare_home_portal_values(self, counters):
        """Override to add discussion channel count to portal home."""
        values = super()._prepare_home_portal_values(counters)
        
        if 'channel_count' in counters:
            try:
                domain = self._get_channel_domain()
                channel_count = request.env['discuss.channel'].search_count(domain)
                values['channel_count'] = channel_count
            except Exception as e:
                _logger.error(f"Error getting channel count: {e}")
                values['channel_count'] = 0
            
        return values
    
    def _get_channel_domain(self):
        """Get domain for channels accessible by current portal user."""
        current_partner = request.env.user.partner_id
        
        domain = [
            ('channel_type', '=', 'channel'),
            ('channel_member_ids.partner_id', '=', current_partner.id)
        ]
        
        return domain
        # return [('channel_type', '=', 'channel')]
        
        
    def _check_channel_access(self, channel_id):
        """Check if current user has access to the specific channel"""
        current_partner = request.env.user.partner_id
        
        channel = request.env['discuss.channel'].sudo().search([
            ('id', '=', channel_id),
            ('channel_type','=','channel'),
            ('channel_member_ids.partner_id', '=', current_partner.id)
        ], limit=1)

        return bool(channel)
    
    def _get_user_channel_membership(self, channel_id):
        """Get the membership record for current user in the specified channel"""
        current_partner = request.env.user.partner_id
        
        membership = request.env['discuss.channel.member'].sudo().search([
            ('channel_id','=',channel_id),
            ('partner_id', '=', current_partner.id)
        ], limit=1)
        
        return membership
    

    @http.route(['/my/discussions', '/my/discussions/page/<int:page>'], type='http', auth="user", website=True)
    def portal_my_discussions(self, page=1, date_begin=None, date_end=None, sortby=None, search=None, search_in='name', groupby='none', **kw):
        """Display discussion channels accessible to the portal user."""
        
        values = self._prepare_portal_layout_values()
        DiscussChannel = request.env['discuss.channel']
        
        domain = self._get_channel_domain()
        
        if search and search_in:
            search_domain = []
            if search_in in ('name', 'all'):
                search_domain.append(('name', 'ilike', search))
            if search_in in ('description', 'all'):
                search_domain.append(('description', 'ilike', search))
            
            if search_domain:
                # domain += OR(search_domain)
                domain.extend(OR(search_domain))

        searchbar_sortings = {
            'name': {'label': 'Name', 'order': 'name asc'},
            'date': {'label': 'Creation Date', 'order': 'create_date desc'},
            'activity': {'label': 'Last Activity', 'order': 'write_date desc'},
        }
        
        if not sortby:
            sortby = 'activity'
        order = searchbar_sortings[sortby]['order']

        searchbar_inputs = {
            'name': {'input': 'name', 'label': 'Search in Name'},
            'description': {'input': 'description', 'label': 'Search in Description'},
            'all': {'input': 'all', 'label': 'Search in All'},
        }

        searchbar_groupby = {
            'none': {'input': 'none', 'label': 'None'},
            'type': {'input': 'channel_type', 'label': 'Type'},
        }

        channel_count = DiscussChannel.search_count(domain)
        pager = request.website.pager(
            url="/my/discussions",
            url_args={
                'date_begin': date_begin, 
                'date_end': date_end, 
                'sortby': sortby, 
                'search_in': search_in, 
                'search': search
            },
            total=channel_count,
            page=page,
            step=self._items_per_page
        )

        channels = DiscussChannel.search(domain, order=order, limit=self._items_per_page, offset=pager['offset'])
        request.session['my_discussions_history'] = channels.ids[:100]

        if groupby == 'type':
            grouped_channels = [DiscussChannel.concat(*g) for k, g in groupbyelem(channels, itemgetter('channel_type'))]
        else:
            grouped_channels = [channels]

        values.update({
            'date': date_begin,
            'date_end': date_end,
            'channels': channels,
            'grouped_channels': grouped_channels,
            'page_name': 'discussion',
            'default_url': '/my/discussions',
            'pager': pager,
            'searchbar_sortings': searchbar_sortings,
            'searchbar_groupby': searchbar_groupby,
            'searchbar_inputs': searchbar_inputs,
            'search_in': search_in,
            'search': search,
            'sortby': sortby,
            'groupby': groupby,
        })
        return request.render("meta_portal_discussion_channel.portal_my_discussions", values)

    @http.route(['/my/discussions/<int:channel_id>'], type='http', auth="user", website=True)
    def portal_discussion_detail(self, channel_id, access_token=None, **kw):
        """Redirect to the discussion channel."""
        try:
            channel_sudo = self._document_check_access('discuss.channel', channel_id, access_token)
        except Exception:
            return request.redirect('/my/discussions')
        
        # domain = self._get_channel_domain()
        # domain.append(('id', '=', channel_id))
        
        # if not request.env['discuss.channel'].search(domain):
        #     return request.redirect('/my/discussions')
        
        if not self._check_channel_access(channel_id):
            current_user = request.env.user
            accessible_channels = request.env['discuss.channel'].search(self._get_channel_domain())
            _logger.info(f"User {current_user.login} has access to channels: {accessible_channels.mapped('name')}")
            return request.redirect('/my/discussions?error=access_denied')
        

        return request.redirect(f'/discuss/channel/{channel_id}')

    @http.route(['/my'], type='http', auth="user", website=True)
    def home(self, **kw):
        """Override portal home to include discussion count."""
        values = self._prepare_portal_layout_values()

        try:
            domain = self._get_channel_domain()
            channel_count = request.env['discuss.channel'].search_count(domain)
            values['channel_count'] = channel_count
        except Exception as e:
            _logger.error(f"Error in home route getting channel count: {e}")
            values['channel_count'] = 0
        
        return request.render("portal.portal_my_home", values)