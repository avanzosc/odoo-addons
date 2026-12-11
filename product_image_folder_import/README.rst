.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
   :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
   :alt: License: AGPL-3

===========================
Product Image Folder Import
===========================

This module imports product variant images from a folder of the server.

Only image files (png, jpg, jpeg, gif, webp) are read; any other file in the
folder is ignored. File names must end with ``<barcode> - NN.<ext>``, for
example::

    YOW - Surfskate Complete - Arica - 10.5 x 33 - 8433975465970 - 01.png

* The variant is found by its barcode.
* The image ``01`` is set as the product image; if the product already has
  an image, it is added as extra product media instead. While the main image
  imported from the folder is set, the image ``01`` is not imported again,
  even if the file was renamed. If that main image is removed, the next
  import loads it again.
* The rest of the images are added as extra product media (eCommerce),
  linked to both the variant and its product template, ordered by their
  number.
* If the product already has images, only the images whose name does not
  match an already loaded image are imported.

Configuration
=============

Go to *Website > Configuration > Settings*, block *Product Images Import*,
set the folder path and click *Import Images*. A scheduled action
*Product: Import images from folder*, inactive by default, can be enabled
to run the import periodically.

Bug Tracker
===========

Bugs are tracked on `GitHub Issues
<https://github.com/avanzosc/odoo-addons/issues>`_. In case of trouble, please
check there if your issue has already been reported.

Credits
=======

Authors
-------

* AvanzOSC

Contributors
------------

* Ana Juaristi <anajuaristi@avanzosc.es>
