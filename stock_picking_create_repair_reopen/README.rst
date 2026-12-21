.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
   :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
   :alt: License: AGPL-3

==================================
Stock Picking Create Repair Reopen
==================================

Glue module between "Repair Order Reopen" and "Stock Picking Create Repair". It is
installed automatically when both are installed.

* A repair order cannot be reopened if it is already in an invoice, or if the
  repaired product has already been delivered.
* When a reopened repair is ended again, the repaired product is not added again to
  the out picking.
* The price of the original sale order line is updated when the repair is ended again.

Bug Tracker
===========

Bugs are tracked on `GitHub Issues
<https://github.com/avanzosc/odoo-addons/issues>`_. In case of trouble, please
check there if your issue has already been reported. If you spotted it first, help
us smash it by providing detailed and welcomed feedback.

Credits
=======

Contributors
------------

* Ana Juaristi <anajuaristi@avanzosc.es>
* Lucía Echeverría <luciaecheverria@avanzosc.es>

Do not contact contributors directly about support or help with technical issues.
