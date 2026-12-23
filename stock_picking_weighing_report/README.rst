.. image:: https://img.shields.io/badge/license-AGPL--3-blue.svg
   :target: https://opensource.org/licenses/AGPL-3.0
   :alt: License: AGPL-3

=============================
Stock Picking Weighing Report
=============================

New report **Weighing Ticket** in the pickings of sale orders, with the layout of the
weighbridge ticket.

* Ticket number and date: number of the picking and its date of transfer (scheduled
  date while it is not done).
* Licence plate of the tractor and, if any, of the trailer.
* In and out hours (HH:MM): start and end hours of the weighing of the picking.
* Transport delivery note number and reference: number and customer reference of the
  sale order.
* Carrier: name and VAT of the carrier contact.
* Loader: name and address of the contact of the picking.
* Origin and destination of the goods: in receptions, the origin is the contact of the
  picking and the destination the address of the warehouse (or of the company); in
  deliveries, the other way round.
* One line per operation with the material, the gross weight (DeCA weight), the tare, the
  discount and the net weight (quantity), and the total net weight under the net
  column. The material is the description of the
  sale order line or, if the description is the name of the product with its internal
  reference, only the name of the product.
* Notes of the picking.

Bug Tracker
===========

Bugs are tracked on `GitHub Issues
<https://github.com/avanzosc/odoo-addons/issues>`_. In case of trouble,
please check there if your issue has already been reported. If you spotted
it first, help us smash it by providing detailed and welcomed feedback.

Credits
=======

Contributors
------------

* Lucía Echeverría <luciaecheverria@avanzosc.es>
* Ana Juaristi <anajuaristi@avanzosc.es>

Do not contact contributors directly about support or help with technical issues.
