.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
    :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
    :alt: License: AGPL-3

======================
Stock Picking Weighing
======================

Manages the weighing of stock pickings with a gross weight, a tare and a net weight.

* New field **Initial Gross Weight** in the picking: the weight of the vehicle with all
  its load, before unloading the products.
* New columns **Gross Weight** and **Tare** in the operations of the picking, before the
  quantity.
* When the tare of an operation is set, the products are weighed one after the other:

  * The gross weight of the operation is the initial gross weight of the picking minus
    the net quantities of the other operations that already have a tare.
  * The quantity (net weight) of the operation is its gross weight minus its tare.
  * The tare cannot be greater than the gross weight.
  * If the tare is set back to zero, the gross weight and the quantity are cleared.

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
