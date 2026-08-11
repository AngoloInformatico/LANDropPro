from app.services.network import local_addresses

def test_network_addresses_have_urls():
    for address in local_addresses(8080):
        assert address.url.startswith("http://") and ":8080" in address.url
