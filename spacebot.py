#!/usr/bin/env python3

import argparse
import functools
import os
import shutil
import ssl
import sys
import tomllib

import irc.client
import irc.connection


class SpaceBot(irc.client.SimpleIRCClient):
    def __init__(self, target, message):
        irc.client.SimpleIRCClient.__init__(self)
        self.target = target
        self.message = message

    def on_welcome(self, connection, event):
        if irc.client.is_channel(self.target):
            connection.join(self.target)

    def on_login_failed(self, connection, event):
        print(event)

    def on_join(self, connection, event):
        self.send_message(self.message)

    def on_disconnect(self, connection, event):
        sys.exit(0)

    def send_message(self, message):
        self.connection.privmsg(self.target, message)
        self.connection.quit("bye")


def main(configfile):
    if os.path.isfile(configfile):
        with open(configfile, "rb") as fh:
            config = tomllib.load(fh)
    else:
        print(f"error: config file does not exist: {configfile}")
        sys.exit(1)

    tmpfile = config["default"]["tmpfile"]
    storage_path = config["storage"]["mountpoint"]

    if not os.path.isdir(storage_path):
        print(f"error: mountpoint does not exist: {storage_path}")
        sys.exit(1)
    else:
        free = shutil.disk_usage(storage_path).free
        if free >= config["storage"]["threshold"]:
            if os.path.exists(tmpfile):
                os.remove(tmpfile)
        elif not os.path.exists(tmpfile):
            message = f"warning: only {int(free/1073741824)} GB disk space left"
            c = SpaceBot(config["irc"]["channel"], message)
            try:
                context = ssl.create_default_context()
                wrapper = functools.partial(context.wrap_socket, server_hostname=config["irc"]["server"])
                c.connect(
                    config["irc"]["server"],
                    config["irc"]["port"],
                    config["irc"]["nickname"],
                    config["irc"]["password"],
                    sasl_login=config["irc"]["username"],
                    username=config["irc"]["username"],
                    connect_factory=irc.connection.Factory(wrapper=wrapper),
                )
                open(tmpfile, 'a').close()
            except irc.client.ServerConnectionError as x:
                print(x)
                sys.exit(1)
            c.start()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('configfile', help="config file")
    args, _ = parser.parse_known_args()
    
    main(args.configfile)
