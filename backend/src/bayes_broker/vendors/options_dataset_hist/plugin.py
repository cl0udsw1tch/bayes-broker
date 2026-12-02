from functools import partial

from bayes_broker.vendors.interface import MarketData, VendorContext, VendorPlugin

from .feed import COVERAGE, NAME, feed


def _market_data(context: VendorContext) -> MarketData:
    return MarketData(name=NAME, coverage=COVERAGE, feed=partial(feed, context.store))


PLUGIN = VendorPlugin(key="options_dataset_hist", name=NAME, market_data=_market_data)
