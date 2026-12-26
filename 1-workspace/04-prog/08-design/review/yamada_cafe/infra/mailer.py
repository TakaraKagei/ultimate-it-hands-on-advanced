class Mailer:
    sent = []

    def send(self, to, body):
        Mailer.sent.append((to, body))
