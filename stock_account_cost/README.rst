.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
    :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
    :alt: License: AGPL-3

==================
Stock account cost
==================

* This module extends the cost security restrictions provided by
  "product_cost_security" to the stock valuation layers.

* In the stock valuation layer list view (*Inventory > Reporting > Valuation*),
  the **Unit Cost** and **Total Value** columns are only displayed to users
  belonging to the "Product costs / Read"" group
  ("product_cost_security.group_product_cost"). Users without this group
  can still see the valuation layers (product, date, quantity, etc.) but
  not their costs or values.

* The module is installed automatically when "stock_account" and
  "product_cost_security_read_permission" are installed.

Bug Tracker
===========

Bugs are tracked on `GitHub Issues
<https://github.com/avanzosc/odoo-addons/issues>`_. In case of trouble,
please check there if your issue has already been reported. If you spotted
it first, help us smash it by providing detailed and welcomed feedback.

Do not contact contributors directly about support or help with technical issues.

Credits
=======

Contributors
------------

* Ana Juaristi <anajuaristi@avanzosc.es>
* Alfredo de la Fuente <alfredodelafuente@avanzosc.es>
