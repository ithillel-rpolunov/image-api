import pytest
import requests_mock
from datetime import datetime, timedelta, timezone
import sys
from pathlib import Path

# Add the project root to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.imagefx import ImageFX, ImageFXError, Prompt
from src.account import Account

@pytest.fixture
def mock_session_response():
    """Fixture to mock the session response from Google Labs API."""
    return {
        "access_token": "test-token",
        "expires": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat().replace('+00:00', 'Z'),
        "user": {"id": "test-user", "name": "Test User"}
    }

@pytest.fixture
def mock_image_generation_response():
    """Fixture to mock the image generation response."""
    return {
        "imagePanels": [{
            "generatedImages": [
                {"mediaId": "img1", "mediaToken": "token1", "url": "http://example.com/img1.jpg"},
                {"mediaId": "img2", "mediaToken": "token2", "url": "http://example.com/img2.jpg"}
            ]
        }]
    }

def test_generate_image_success(mock_session_response, mock_image_generation_response):
    """Tests successful image generation."""
    with requests_mock.Mocker() as m:
        m.get("https://labs.google/fx/api/auth/session", json=mock_session_response)
        m.post("https://aisandbox-pa.googleapis.com/v1:runImageFx", json=mock_image_generation_response)

        fx = ImageFX("test-cookie")
        prompt = Prompt("a test prompt")
        images = fx.generate_image(prompt)

        assert len(images) == 2
        assert images[0].media_id == "img1"
        assert images[1].url == "http://example.com/img2.jpg"

def test_generate_image_server_error(mock_session_response):
    """Tests image generation failure due to a server error."""
    with requests_mock.Mocker() as m:
        m.get("https://labs.google/fx/api/auth/session", json=mock_session_response)
        m.post("https://aisandbox-pa.googleapis.com/v1:runImageFx", status_code=500)

        fx = ImageFX("test-cookie")
        prompt = Prompt("a test prompt")
        with pytest.raises(ImageFXError, match="Failed to generate image"):
            fx.generate_image(prompt)

def test_generate_image_empty_response(mock_session_response):
    """Tests image generation with an empty response from the server."""
    with requests_mock.Mocker() as m:
        m.get("https://labs.google/fx/api/auth/session", json=mock_session_response)
        m.post("https://aisandbox-pa.googleapis.com/v1:runImageFx", json={})

        fx = ImageFX("test-cookie")
        prompt = Prompt("a test prompt")
        with pytest.raises(ImageFXError, match="Server responded with empty images"):
            fx.generate_image(prompt)
