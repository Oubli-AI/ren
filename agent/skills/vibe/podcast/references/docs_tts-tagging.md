> For clean Markdown of any page, append .md to the page URL.
> For a complete documentation index, see https://developers.deepgram.com/llms.txt.

# Tagging TTS requests

`tag` *string*

Text-to-Speech Request  Text-to-Speech Stream  All available languages

Our Tagging feature allows you to label your text-to-speech API requests for the purpose of identification during usage reporting. You can also apply tags to API Keys; if you do, any tags applied to the API Key running the API request will also be applied to the request itself.

## Enable feature

To enable Tagging, when you call Deepgram's text-to-speech API, add a `tag` parameter in the query string and set it to the tag you would like to recognize:

`tag=VALUE`

To generate speech from text, run the following cURL command in a terminal or your favorite API client. Please be aware that once you have set a tag, you cannot modify it.

**`cURL`**

```bash cURL
curl \
  --request POST \
  --header 'Authorization: Token YOUR_DEEPGRAM_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{"text": "Hello, how can I help you today?"}' \
  --url 'https://api.deepgram.com/v1/speak?model=aura-2-thalia-en&tag=VALUE'\
  --output test_audio.wav
```

> **Warning**
>
> Replace `YOUR_DEEPGRAM_API_KEY` with your [Deepgram API Key](/docs/create-additional-api-keys).

## Filter requests by tag

Once applied, you can identify tags associated with API requests returned by the [Get All Requests](/reference/manage/requests/list), [Get Request](/reference/manage/requests/get), and [Get Fields](/reference/manage/billing/fields/get) endpoints.

You can also directly query requests by tag at the [Summarize Usage](/reference/manage/usage/get) endpoint.

**`cURL`**

```bash cURL
curl \
  --request GET \
  --header 'Authorization: Token YOUR_DEEPGRAM_API_KEY' \
  --header 'content-type: application/json' \
  --url 'https://api.deepgram.com/v1/projects/PROJECT_ID/usage?tag=TEST'
```

> **Warning**
>
> Replace the placeholder `PROJECT_ID` with your Deepgram Console Project ID, `VALUE` with your tag, and `YOUR_DEEPGRAM_API_KEY` with your Deepgram API Key.

## Tag limits

Tags are limited to 128 characters per tag and 500 unique tags per day.

## Special considerations

### White Space or Special Characters

If your tag or extra metadata includes spaces or special characters, be sure to URL encode it:

`tag=marketing%20team` or `tag=marketing+team`

### Apply multiple instances

To apply multiple tags or multiple extra key-value pairs, submit the query parameter multiple times in your API request:

`tag=marketing&tag=legal`

## Comparison to Extra Metadata

[Extra Metadata](/docs/extra-metadata) is a similar feature to Tagging. Where Tagging is primarily intended for tracking and filtering usage, Extra Metadata is useful for passing data to downstream processing steps.

Below is a comparison table summarizing the main differences between the two features:

|                                                           | Tagging   | Extra Metadata |
| --------------------------------------------------------- | --------- | -------------- |
| Primarily for passing data to downstream processing steps | ❌         | ✅              |
| Primarily for tracking usage                              | ✅         | ❌              |
| Configurable per request                                  | ✅         | ✅              |
| Configurable per API key                                  | ✅         | ❌              |
| Character limit per value                                 | 128 chars | 2048 chars     |
| Can be used to filter usage                               | ✅         | ❌              |
| Can specify a key in a key-value pair                     | ❌         | ✅              |
| Can specify a value in a key-value pair                   | ✅         | ✅              |

---