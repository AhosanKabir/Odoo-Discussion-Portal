.. image:: https://img.shields.io/badge/license-AGPL--3-blue.svg
   :target: https://www.gnu.org/licenses/agpl-3.0-standalone.html
   :alt: License: AGPL-3

===========================================
Portal Feature Architecture Guide
===========================================

Building Custom Portal Features in Odoo 18
------------------------------------------

A complete architecture guide covering:
- Controller inheritance
- Domain construction
- Template patterns
- Security and error handling
- Search & filter design
- Extensibility hooks

Installation
============

This is an architecture guide (not a module).
To apply:
1. Create your custom module in Odoo 18.
2. Add controllers inheriting from ``CustomerPortal``.
3. Build templates extending ``portal.portal_layout``.
4. Use patterns below for domain, search, security, etc.

Configuration
=============

No special configuration needed.
Use the guide as your standard architecture reference.

Usage
=====

Follow these sections for details:

Overall Architecture Pattern
============================

::

    ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
    │   Templates     │    │   Controllers   │    │    Models       │
    │   (XML Views)   │◄───│   (Python)      │◄───│   (Business)    │
    └─────────────────┘    └─────────────────┘    └─────────────────┘
            │                       │                       │
            ▼                       ▼                       ▼
    ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
    │   Frontend      │    │   Routes &      │    │   Data Access   │
    │   User Interface│    │   Logic         │    │   & Security    │
    └─────────────────┘    └─────────────────┘    └─────────────────┘


Controller Layer Architecture
=============================

Inheritance Strategy
--------------------

.. code-block:: python

    class DiscussionPortal(CustomerPortal):
        # Inherit from portal.controllers.portal.CustomerPortal

**Why CustomerPortal?**
- Built-in authentication
- Portal layout integration
- Pagination, search, sorting utilities
- Security and access control

Method Categories in Portal Controllers
--------------------------------------

1. Home Integration:

.. code-block:: python

    def _prepare_home_portal_values(self, counters):
        # Call super(), then add your data

2. Domain Construction:

.. code-block:: python

    def _get_channel_domain(self):
        # Define what records user can access

3. List View Routes:

.. code-block:: python

    @http.route(['/my/feature', '/my/feature/page/<int:page>'])
    def portal_my_feature(self, page=1, **kw):
        # Search + Sort + Filter + Paginate

4. Detail View Routes:

.. code-block:: python

    @http.route(['/my/feature/<int:record_id>'])
    def portal_feature_detail(self, record_id, **kw):
        # Access check + Render or Redirect


Domain Construction Patterns
============================

Progressive Complexity Approach
-------------------------------

.. code-block:: python

    def _get_domain(self):
        base_domain = [('field', '=', 'value')]
        access_conditions = []
        if condition:
            access_conditions.append(('access_field', 'op', 'value'))
        if access_conditions:
            return base_domain + OR(access_conditions)
        return base_domain

Domain Debugging Strategy
-------------------------

.. code-block:: python

    import logging
    _logger = logging.getLogger(__name__)

    def _get_domain(self):
        domain = [('basic', '=', 'condition')]
        _logger.info(f"Base domain: {domain}")
        try:
            count = self.env['model'].search_count(domain)
            _logger.info(f"Domain works, count: {count}")
        except Exception as e:
            _logger.error(f"Domain error: {e}")
            return [('id', '=', False)]
        return domain


Template Architecture Patterns
==============================

Template Inheritance Hierarchy
------------------------------

.. code-block:: xml

    <!-- Base Portal Layout -->
    <template id="portal_layout">

    <!-- Feature-Specific Layout -->
    <template id="feature_layout" inherit_id="portal.portal_layout">

    <!-- Breadcrumb Integration -->
    <template id="breadcrumb_extension" inherit_id="portal.portal_breadcrumbs">

    <!-- Home Page Integration -->
    <template id="home_integration" inherit_id="portal.portal_my_home">


Template Component Patterns
--------------------------

Breadcrumb:

.. code-block:: xml

    <xpath expr="//ol[hasclass('o_portal_submenu')]" position="inside">
        <li t-if="page_name == 'feature'" class="breadcrumb-item">
            <a href="/my/feature">Feature Name</a>
        </li>
    </xpath>

Home Card:

.. code-block:: xml

    <t t-call="portal.portal_docs_entry">
        <t t-set="icon" t-value="'/module/static/icon.svg'"/>
        <t t-set="title">Feature Title</t>
        <t t-set="url" t-value="'/my/feature'"/>
        <t t-set="text">Description</t>
        <t t-set="placeholder_count" t-value="'count_var'"/>
    </t>

List Table:

.. code-block:: xml

    <t t-call="portal.portal_table">
        <thead><!-- Headers --></thead>
        <tbody>
            <t t-foreach="records" t-as="record">
                <tr><!-- Data rows --></tr>
            </t>
        </tbody>
    </t>


Error Handling Architecture
===========================

Layered Error Handling
----------------------

.. code-block:: python

    def route_method(self):
        try:
            return self._safe_operation()
        except Exception:
            return request.redirect('/my')

    def _safe_operation(self):
        try:
            domain = self._get_domain()
            return env['model'].search(domain)
        except Exception as e:
            _logger.error(f"Operation failed: {e}")
            return env['model'].browse()

    def _prepare_values(self):
        values = super()._prepare_values()
        try:
            values['count'] = self._get_count()
        except Exception:
            values['count'] = 0
        return values


Security Architecture Patterns
==============================

Access Control Layers
---------------------

.. code-block:: python

    def _get_access_domain(self):
        user = request.env.user
        base_domain = [('active', '=', True)]
        user_conditions = []
        if user.partner_id:
            user_conditions.append(('partner_id', '=', user.partner_id.id))
        if user.groups_id:
            user_conditions.append(('group_ids', 'in', user.groups_id.ids))
        if user_conditions:
            return base_domain + OR(user_conditions)
        return [('id', '=', False)]


Route Protection
----------------

.. code-block:: python

    @http.route(['/my/feature/<int:record_id>'], auth="user")
    def detail_view(self, record_id, access_token=None, **kw):
        try:
            record = self._document_check_access('model.name', record_id, access_token)
        except:
            return request.redirect('/my/feature')
        domain = self._get_access_domain() + [('id', '=', record_id)]
        if not request.env['model.name'].search(domain):
            return request.redirect('/my/feature')
        return self._render_detail(record)


Search and Filter Architecture
==============================

Search Implementation
---------------------

.. code-block:: python

    def portal_list_view(self, search=None, search_in='name', **kw):
        domain = self._get_base_domain()
        if search and search_in:
            search_conditions = []
            if search_in in ('name', 'all'):
                search_conditions.append(('name', 'ilike', search))
            if search_in in ('description', 'all'):
                search_conditions.append(('description', 'ilike', search))
            if search_conditions:
                domain += OR(search_conditions)


Sorting and Grouping
--------------------

.. code-block:: python

    searchbar_sortings = {
        'name': {'label': 'Name', 'order': 'name asc'},
        'date': {'label': 'Date', 'order': 'create_date desc'},
        'activity': {'label': 'Activity', 'order': 'write_date desc'},
    }

    searchbar_groupby = {
        'none': {'input': 'none', 'label': 'None'},
        'type': {'input': 'type_field', 'label': 'Type'},
        'status': {'input': 'status_field', 'label': 'Status'},
    }


Development Methodology
=======================

Progressive Development Steps
-----------------------------

1. Basic Structure – route + template
2. Data Integration – domain + list
3. Portal Integration – home page + breadcrumbs
4. Security – domain + auth
5. Features – search, sort, pagination


Debugging Strategy
------------------

.. code-block:: python

    import logging
    _logger = logging.getLogger(__name__)
    _logger.info(f"Request params: {kw}")
    _logger.info(f"Domain: {domain}")
    try:
        operation()
    except Exception as e:
        _logger.error(f"Operation failed: {e}", exc_info=True)


Common Pitfalls and Solutions
=============================

Wrong vs Correct domain:

.. code-block:: python

    # ❌ Nested lists
    domain = ['&', ('a', '=', 1), '|', ('b', '=', 2), ('c', '=', 3)]

    # ✅ Use helper functions
    domain = [('a', '=', 1)] + OR([('b', '=', 2), ('c', '=', 3)])


Wrong vs Correct template:

.. code-block:: xml

    <!-- ❌ Standalone template -->
    <template id="my_template">
        <div>Content</div>
    </template>

    <!-- ✅ Inherit from portal -->
    <template id="my_template">
        <t t-call="portal.portal_layout">
            <div>Content</div>
        </t>
    </template>


Future Extensibility Patterns
=============================

Hook Methods
------------

.. code-block:: python

    class MyPortal(CustomerPortal):
        def _get_base_domain(self):
            return [('active', '=', True)]

        def _prepare_record_values(self, record):
            return {'record': record}

        def _get_access_domain(self):
            return self._get_base_domain()


Modular Templates
-----------------

.. code-block:: xml

    <template id="portal_feature_base">
        <t t-call="portal.portal_layout">
            <t t-call="module.portal_feature_header"/>
            <div class="content">
                <t t-call="module.portal_feature_content"/>
            </div>
            <t t-call="module.portal_feature_footer"/>
        </t>
    </template>


Mental Model for Problem Solving
================================

1. What am I trying to achieve?
2. What data do I need?
3. Who can access what?
4. How should it look?
5. Where does it fit?
6. How do I test it?
7. What can go wrong?


Reusable Code Patterns
======================

- Controller inheritance and method structure
- Domain construction with error handling
- Template inheritance hierarchy
- Search and pagination
- Hook methods for customization


This ensures features are:
- **Secure**
- **Maintainable**
- **Extensible**
- **User-friendly**
- **Aligned with Odoo best practices**

---

To contribute or extend, use this as your starting architecture guide.
