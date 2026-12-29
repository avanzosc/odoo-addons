.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
    :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
    :alt: License: AGPL-3

========================
Purchase Order Usability
========================

Usability improvements for purchase orders:

* New stored field "Warehouse" on purchase orders, taken from the warehouse of
  the operation type.
* In the RFQ and purchase order list views, new optional columns:
  "Arrival" (effective date), "Warehouse" and "Created on".
* In the RFQ list view, the "Order Deadline" is shown as a plain date.
* In the purchase order form, the "Order Deadline" is always visible, also in
  confirmed orders.
* In the RFQ and purchase order searches, new date filters and group bys for
  "Arrival", "Confirmation Date" and "Created on", and a "Warehouse" group by.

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

* Berezi Amubieta <bereziamubieta@avanzosc.es>
* Ana Juaristi <anajuaristi@avanzosc.es>
* Oihane Crucelaegui <oihanecrucelaegi@avanzosc.es>
