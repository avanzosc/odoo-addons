.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
   :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
   :alt: License: AGPL-3

=================================
Stock - Reordering Rule Usability
=================================

.. |badge1| image:: https://img.shields.io/badge/licence-AGPL--3-blue.png
    :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
    :alt: License: AGPL-3
.. |badge2| image:: https://img.shields.io/badge/github-avanzosc%2Fodoo--addons-lightgray.png?logo=github
    :target: https://github.com/avanzosc/odoo-addons/tree/18.0/stock_orderpoint_usability
    :alt: avanzosc/odoo-addons

|badge1| |badge2|

This module makes reordering rules easier to work with. It shows more stock
information on each rule, highlights the rules whose forecasts do not match, and
adds a wizard to generate rules for several locations at once.

Features
========

Stock quantities on reordering rules
------------------------------------

The following read-only quantities are calculated for the product and location
of each rule, including the child locations:

* **Forecasted**: quantity on hand - outgoing + incoming.
* **Incoming**: planned incoming quantity.
* **Outgoing**: planned outgoing quantity.
* **Pending Incoming**: incoming quantity of draft stock moves.
* **Pending Outgoing**: outgoing quantity of draft stock moves.
* **Forecasted with Pending**: forecasted + pending incoming - pending outgoing.

They are available in these views:

* **List view**: *Forecasted* is displayed by default and the other quantities
  are optional columns, hidden by default. The name of the rule is also
  displayed.
* **Form view**: a new group displays *On Hand*, *Forecast*, *Forecasted*,
  *To Order*, *Incoming* and *Outgoing*, with their unit of measure.

Differences between forecasts
-----------------------------

Two similar quantities are shown on each rule:

* **Forecast** (standard Odoo): takes into account the lead times of the rule
  and the quantities already being procured.
* **Forecasted** (this module): takes into account all the planned moves,
  whatever their date.

When they are different, *Forecasted* is displayed in red in the list and form
views. The **Virtual Available Distinct Forecast** filter of the replenishment
view finds those rules.

This mark is saved each time the quantities of the rule are calculated, for
example when the rule is displayed, so the filter uses the result of the last
calculation.

Generation of reordering rules
------------------------------

A wizard generates rules for one or more internal locations, in two ways:

* **Generate from Location**: takes the rules of an origin location, including
  the archived ones, as a model for the destination locations. If a destination
  location already has a rule for the product, its minimum quantity, maximum
  quantity and multiple quantity are updated. Otherwise, the rule is copied.
* **Generate 0 Min/Max**: creates a rule with minimum and maximum quantities set
  to 0 for each storable product in each destination location. Products that
  already have a rule in the location, even an archived one, are skipped.

Usage
=====

To generate reordering rules:

#. Go to *Inventory > Configuration > Products > Generate Orderpoint Rules*.
   Inventory administrator permissions are required.
#. Select the generation type.
#. For *Generate from Location*, select the origin location in *From Location*.
#. Select one or more destination locations in *To Location*.
#. Click *Generate Orderpoints*.

To find the rules with different forecasts:

#. Go to *Inventory > Operations > Replenishment*.
#. Apply the *Virtual Available Distinct Forecast* filter.

Bug Tracker
===========

Bugs are tracked on `GitHub Issues <https://github.com/avanzosc/odoo-addons/issues>`_.
In case of trouble, please check there if your issue has already been reported.
If you spotted it first, help us to smash it by providing a detailed and welcomed
feedback.

Do not contact contributors directly about support or help with technical issues.

Credits
=======

Authors
-------
* AvanzOSC


Contributors
------------
- Ana Juaristi <anajuaristi@avanzosc.es>
- Alfredo de la Fuente <alfredodelafuente@avanzosc.es>
