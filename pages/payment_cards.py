from pages.dummypay_base import DummyPayBase


class PaymentCards(DummyPayBase):
    def is_loaded(self):
        return self.page.get_by_role("heading", name="Payment Cards").is_visible()