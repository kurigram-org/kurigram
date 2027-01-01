Update Handlers
===============

Handlers are used to instruct Pyrogram about which kind of updates you'd like to handle with your callback functions.
For a much more convenient way of registering callback functions have a look at :doc:`Decorators <decorators>` instead.

.. code-block:: python

    from pyrogram import Client
    from pyrogram.handlers import MessageHandler

    app = Client("my_account")


    def dump(client, message):
        print(message)


    app.add_handler(MessageHandler(dump))

    app.run()

-----

.. currentmodule:: pyrogram.handlers

Index
-----

.. hlist::
    :columns: 3

    {handlers_hlist}

-----

Details
-------

.. Handlers
{handlers_details}
