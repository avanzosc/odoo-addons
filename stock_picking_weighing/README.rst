.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
    :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
    :alt: License: AGPL-3

======================
Stock Picking Weighing
======================

Manages the weighing of stock pickings with a gross weight, a tare and a net weight.

* The **DeCA Weight** of the operations (module *l10n_es_deca_oca_origin*) is used as
  their gross weight: what the vehicle weighs. It is moved before the quantity, with
  the new column **Tare**. So the gross weight is the one shown in the DeCA document
  and in the reports.
* Each operation is weighed on its own, the others are not changed. When its DeCA
  weight, tare or discount change, the quantity (net weight) is its DeCA weight minus
  its tare minus its discount:

  * With only the DeCA weight, the quantity is the DeCA weight.
  * The tare can be entered before the DeCA weight: then the quantity is not changed
    until the DeCA weight is entered.
  * The tare cannot be greater than the DeCA weight.
* New column **Discount** in the operations, after the tare, entered by hand. It cannot
  be negative and it must be lower than the tare, so the tare must be entered first.
  When a discount is entered, the operation is marked as **Picked**.
* The **Picked** column is shown next to the quantity.
* The **Validate** button is hidden while there is an operation that is not picked.
* Weighing dates and hours in the picking:

  * **Start Date** is set with the current date and time when the first tare is
    entered, and **Start Hour** shows its hour.
  * **End Date** is set with the current date and time when all the operations have a
    tare, and **End Hour** shows its hour. If an operation without tare is added
    later, the end date is cleared until it has a tare.
  * The hours are computed in the time zone of the user and are shown after their date,
    on the same line.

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
