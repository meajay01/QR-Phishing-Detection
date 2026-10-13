import ipaddress
from urllib.parse import urlsplit


def extract_url_features(url):
    url = url.strip()

    if not url:
        raise ValueError("URL cannot be empty")

    # Support URLs without a scheme while preserving original text.
    parse_value = (
        url
        if "://" in url or url.startswith("//")
        else "//" + url
    )

    parsed = urlsplit(parse_value)
    host = parsed.hostname

    if not host:
        raise ValueError("URL has no hostname")
    try:
        ipaddress.ip_address(host)
        host_is_ip = 1
    except ValueError:
        host_is_ip = 0
    features = {
        "url_length": len(url),
        "hostname_length": len(host),
        "path_length": len(parsed.path),
        "query_length": len(parsed.query),
        "digit_count": sum(char in "0123456789" for char in url),
        "dot_count": url.count("."),
        "hyphen_count": url.count("-"),
        "at_count": url.count("@"),
        "question_count": url.count("?"),
        "ampersand_count": url.count("&"),
        "percent_count": url.count("%"),
        "uses_https": int(parsed.scheme.lower() == "https"),
        "host_is_ip": host_is_ip,
        "has_userinfo": int(parsed.username is not None),
    }

    return features


if __name__ == "__main__":
    entered_url = input("Enter URL: ")

    try:
        features = extract_url_features(entered_url)

        print("\nURL Features")
        for name, value in features.items():
            print(f"{name}: {value}")

    except ValueError as error:
        print("Error:", error)