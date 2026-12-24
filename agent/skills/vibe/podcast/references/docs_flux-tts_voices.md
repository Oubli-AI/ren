> For clean Markdown of any page, append .md to the page URL.
> For a complete documentation index, see https://developers.deepgram.com/llms.txt.

# Flux TTS Voices & Languages

Deepgram Flux TTS voices use the model string format `flux-{voice}-{language}` (for example `flux-sienna-en`). The same voice catalog is served on both `/v2/speak` transports: the [streaming WebSocket](/docs/flux-tts/quickstart) and [batch REST](/docs/flux-tts/batch). Every voice in every language is also available in the [Voice Agent API](/docs/voice-agent-tts-models#flux-tts).

## Selecting a voice

Pass the model string on connection:

```
wss://api.deepgram.com/v2/speak?model=flux-sienna-en
```

Every voice handles general conversational synthesis. Use the tables below to shortlist, then listen before you build:

* **[Playground](https://playground.deepgram.com/?endpoint=speak):** generate your own text with any voice.
* **[talk.deepgram.com](https://talk.deepgram.com):** have a live conversation with a voice agent that uses the voice, to hear how it sounds in a real call.

## Featured voices

Start here. The featured voices are the strongest all-rounders in the catalog and the most versatile across customer service, IVR, narration, and casual chat. Browse [More voices](#more-voices) below for additional accents when you're matching a specific brand or audience.

| Voice    | Model              | Accent          | Gender |
| -------- | ------------------ | --------------- | ------ |
| Sienna   | `flux-sienna-en`   | American        | Female |
| Jordan   | `flux-jordan-en`   | American        | Male   |
| Jess     | `flux-jess-en`     | American        | Female |
| Warren   | `flux-warren-en`   | British         | Male   |
| Heather  | `flux-heather-en`  | American        | Female |
| Cole     | `flux-cole-en`     | American        | Male   |
| Hannah   | `flux-hannah-en`   | American        | Female |
| Cliff    | `flux-cliff-en`    | American        | Male   |
| Sean     | `flux-sean-en`     | British         | Male   |
| Florence | `flux-florence-en` | British         | Female |
| Sasha    | `flux-sasha-en`    | American (AAVE) | Female |
| Ross     | `flux-ross-en`     | Australian      | Male   |
| Tegan    | `flux-tegan-en`    | Australian      | Female |
| Kai      | `flux-kai-en`      | Singaporean     | Male   |
| Maeve    | `flux-maeve-en`    | Irish           | Female |
| Rohan    | `flux-rohan-en`    | Indian          | Male   |

## More voices

The rest of the catalog. Every voice here handles general conversational synthesis; the [featured voices](#featured-voices) above are the strongest all-rounders.

In the Accent column, a bare label such as British names a regional variety of English. A label such as Twi accent marks English spoken with that language's native accent. A parenthetical such as Southern or Northeast names a region within that variety. AAVE is African American Vernacular English.

| Voice    | Model              | Accent                | Gender |
| -------- | ------------------ | --------------------- | ------ |
| Aisha    | `flux-aisha-en`    | Hausa accent          | Female |
| Alexis   | `flux-alexis-en`   | American              | Female |
| Alicia   | `flux-alicia-en`   | American (Southern)   | Female |
| Alma     | `flux-alma-en`     | Bosnian accent        | Female |
| Ama      | `flux-ama-en`      | Twi accent            | Female |
| Aruzhan  | `flux-aruzhan-en`  | Kazakh accent         | Female |
| Ayana    | `flux-ayana-en`    | Kazakh accent         | Female |
| Bree     | `flux-bree-en`     | American              | Female |
| Brittany | `flux-brittany-en` | American              | Female |
| Brooke   | `flux-brooke-en`   | American              | Female |
| Bruce    | `flux-bruce-en`    | American              | Male   |
| Bukola   | `flux-bukola-en`   | Yoruba accent         | Female |
| Claire   | `flux-claire-en`   | British               | Female |
| Clark    | `flux-clark-en`    | American              | Male   |
| Colin    | `flux-colin-en`    | British               | Male   |
| Conor    | `flux-conor-en`    | Irish                 | Male   |
| Dawit    | `flux-dawit-en`    | Amharic accent        | Male   |
| Deepak   | `flux-deepak-en`   | Hindi accent          | Male   |
| Denise   | `flux-denise-en`   | American              | Female |
| Dennis   | `flux-dennis-en`   | American              | Male   |
| Devon    | `flux-devon-en`    | American (AAVE)       | Male   |
| Diane    | `flux-diane-en`    | American              | Female |
| Donovan  | `flux-donovan-en`  | American              | Male   |
| Drew     | `flux-drew-en`     | American              | Male   |
| Drita    | `flux-drita-en`    | Albanian accent       | Female |
| Elijah   | `flux-elijah-en`   | American              | Male   |
| Elise    | `flux-elise-en`    | American              | Female |
| Elmarie  | `flux-elmarie-en`  | Afrikaans accent      | Female |
| Farah    | `flux-farah-en`    | Haitian Creole accent | Female |
| Gemma    | `flux-gemma-en`    | British               | Female |
| Gina     | `flux-gina-en`     | American (Northeast)  | Female |
| Giorgio  | `flux-giorgio-en`  | Italian accent        | Male   |
| Gunel    | `flux-gunel-en`    | Azerbaijani accent    | Female |
| Hal      | `flux-hal-en`      | Canadian              | Male   |
| Haley    | `flux-haley-en`    | American              | Female |
| Hao      | `flux-hao-en`      | Mandarin accent       | Male   |
| Harpreet | `flux-harpreet-en` | Punjabi accent        | Female |
| Harriet  | `flux-harriet-en`  | British               | Female |
| Hendrik  | `flux-hendrik-en`  | South African         | Male   |
| Hoa      | `flux-hoa-en`      | Vietnamese accent     | Female |
| Holly    | `flux-holly-en`    | American              | Female |
| Ingrid   | `flux-ingrid-en`   | German accent         | Female |
| Jack     | `flux-jack-en`     | British               | Male   |
| Jamila   | `flux-jamila-en`   | Hausa accent          | Female |
| Jiayi    | `flux-jiayi-en`    | Singaporean           | Female |
| Kamran   | `flux-kamran-en`   | Farsi accent          | Male   |
| Karim    | `flux-karim-en`    | Arabic accent         | Male   |
| Katya    | `flux-katya-en`    | Russian accent        | Female |
| Kelsey   | `flux-kelsey-en`   | American              | Female |
| Kit      | `flux-kit-en`      | British               | Male   |
| Klara    | `flux-klara-en`    | Czech accent          | Female |
| Kofi     | `flux-kofi-en`     | Twi accent            | Male   |
| Leon     | `flux-leon-en`     | Mandarin accent       | Male   |
| Levan    | `flux-levan-en`    | Georgian accent       | Male   |
| Lorena   | `flux-lorena-en`   | Spanish accent        | Female |
| Lucie    | `flux-lucie-en`    | French accent         | Female |
| Madhura  | `flux-madhura-en`  | Marathi accent        | Female |
| Manzi    | `flux-manzi-en`    | Kinyarwanda accent    | Male   |
| Marcelo  | `flux-marcelo-en`  | Filipino              | Male   |
| Marcus   | `flux-marcus-en`   | American              | Male   |
| Meena    | `flux-meena-en`    | Indian                | Female |
| Meghan   | `flux-meghan-en`   | American              | Female |
| Mikel    | `flux-mikel-en`    | Basque accent         | Male   |
| Miles    | `flux-miles-en`    | American              | Male   |
| Modou    | `flux-modou-en`    | Wolof accent          | Male   |
| Nandini  | `flux-nandini-en`  | Kannada accent        | Female |
| Nasreen  | `flux-nasreen-en`  | British               | Female |
| Naveen   | `flux-naveen-en`   | Indian                | Male   |
| Omar     | `flux-omar-en`     | Hausa accent          | Male   |
| Paige    | `flux-paige-en`    | American              | Female |
| Pascal   | `flux-pascal-en`   | French accent         | Male   |
| Priya    | `flux-priya-en`    | Indian                | Female |
| Raffaele | `flux-raffaele-en` | Italian accent        | Male   |
| Rajesh   | `flux-rajesh-en`   | Kannada accent        | Male   |
| Ramon    | `flux-ramon-en`    | Spanish accent        | Male   |
| Ray      | `flux-ray-en`      | Cantonese accent      | Male   |
| Reza     | `flux-reza-en`     | Indonesian accent     | Male   |
| Ricardo  | `flux-ricardo-en`  | Portuguese accent     | Male   |
| Rina     | `flux-rina-en`     | Indonesian accent     | Female |
| Riya     | `flux-riya-en`     | Bengali accent        | Female |
| Roya     | `flux-roya-en`     | Farsi accent          | Female |
| Rufus    | `flux-rufus-en`    | British               | Male   |
| Rukundo  | `flux-rukundo-en`  | Kinyarwanda accent    | Male   |
| Russ     | `flux-russ-en`     | American              | Male   |
| Saima    | `flux-saima-en`    | Urdu accent           | Female |
| Sandip   | `flux-sandip-en`   | Nepali accent         | Male   |
| Sandy    | `flux-sandy-en`    | Singaporean           | Female |
| Selma    | `flux-selma-en`    | Bosnian accent        | Female |
| Sergei   | `flux-sergei-en`   | Russian accent        | Male   |
| Sharon   | `flux-sharon-en`   | Australian            | Female |
| Siya     | `flux-siya-en`     | Zulu accent           | Male   |
| Smriti   | `flux-smriti-en`   | Nepali accent         | Female |
| Sora     | `flux-sora-en`     | Japanese accent       | Female |
| Steph    | `flux-steph-en`    | British               | Female |
| Steve    | `flux-steve-en`    | American              | Male   |
| Tamara   | `flux-tamara-en`   | Macedonian accent     | Female |
| Tanner   | `flux-tanner-en`   | British               | Male   |
| Tara     | `flux-tara-en`     | American              | Female |
| Tekla    | `flux-tekla-en`    | Georgian accent       | Female |
| Thandi   | `flux-thandi-en`   | Xhosa accent          | Female |
| Tiago    | `flux-tiago-en`    | Portuguese accent     | Male   |
| Tobi     | `flux-tobi-en`     | Yoruba accent         | Male   |
| Vanessa  | `flux-vanessa-en`  | American (AAVE)       | Female |
| Wade     | `flux-wade-en`     | American              | Male   |
| Werner   | `flux-werner-en`   | German accent         | Male   |
| Wes      | `flux-wes-en`      | American              | Male   |
| Yared    | `flux-yared-en`    | Amharic accent        | Male   |
| Yue      | `flux-yue-en`      | Mandarin accent       | Female |
| Zoe      | `flux-zoe-en`      | Cantonese accent      | Female |
| Zoran    | `flux-zoran-en`    | Macedonian accent     | Male   |

## Dutch

| Voice   | Model             | Accent | Gender | Age         | Character                         | Use cases                                 |
| ------- | ----------------- | ------ | ------ | ----------- | --------------------------------- | ----------------------------------------- |
| Anouk   | `flux-anouk-nl`   | Dutch  | Female | Young Adult | Clear, professional, warm         | Customer service, IVR, narration          |
| Bram    | `flux-bram-nl`    | Dutch  | Male   | Adult       | Calm, clear, engaging             | Customer service, narration, IVR          |
| Fleur   | `flux-fleur-nl`   | Dutch  | Female | Adult       | Clear, professional, approachable | Customer service, IVR, narration          |
| Irene   | `flux-irene-nl`   | Dutch  | Female | Adult       | Clear, calm, warm                 | Customer service, IVR, narration          |
| Luuk    | `flux-luuk-nl`    | Dutch  | Male   | Adult       | Calm, clear, professional         | Customer service, IVR, financial services |
| Monique | `flux-monique-nl` | Dutch  | Female | Adult       | Clear, warm, professional         | Customer service, IVR, narration          |
| Ruben   | `flux-ruben-nl`   | Dutch  | Male   | Adult       | Deep, calm, clear                 | Customer service, narration, IVR          |
| Sanne   | `flux-sanne-nl`   | Dutch  | Female | Young Adult | Approachable, clear, warm         | Customer service, narration, IVR          |
| Yvonne  | `flux-yvonne-nl`  | Dutch  | Female | Adult       | Clear, warm, professional         | Customer service, IVR, narration          |

## Dutch (Flemish)

| Voice  | Model            | Accent  | Gender | Age         | Character                       | Use cases                        |
| ------ | ---------------- | ------- | ------ | ----------- | ------------------------------- | -------------------------------- |
| Dirk   | `flux-dirk-nl`   | Flemish | Male   | Adult       | Deep, calm, clear               | Customer service, narration, IVR |
| Lotte  | `flux-lotte-nl`  | Flemish | Female | Young Adult | Cheerful, clear, warm           | Customer service, IVR, narration |
| Niels  | `flux-niels-nl`  | Flemish | Male   | Adult       | Clear, calm, approachable       | Customer service, narration, IVR |
| Veerle | `flux-veerle-nl` | Flemish | Female | Adult       | Calm, professional, comfortable | Customer service, IVR, narration |

## French

| Voice     | Model               | Accent   | Gender | Age         | Character                        | Use cases                                       |
| --------- | ------------------- | -------- | ------ | ----------- | -------------------------------- | ----------------------------------------------- |
| Arnaud    | `flux-arnaud-fr`    | French   | Male   | Adult       | Clear, calm, patient             | IVR, customer service, narration                |
| Benoit    | `flux-benoit-fr`    | Canadian | Male   | Adult       | Deep, clear, natural             | Customer service, IVR, narration                |
| Brigitte  | `flux-brigitte-fr`  | Canadian | Female | Adult       | Clear, warm, polite              | Customer service, IVR, narration                |
| Camille   | `flux-camille-fr`   | French   | Female | Young Adult | Clear, professional, polite      | Customer service, IVR, narration                |
| Chloe     | `flux-chloe-fr`     | French   | Female | Young Adult | Clear, professional, polite      | Customer service, narration, IVR                |
| Florian   | `flux-florian-fr`   | French   | Male   | Adult       | Clear, energetic, natural        | Customer service, narration, IVR                |
| Julien    | `flux-julien-fr`    | French   | Male   | Adult       | Clear, calm, warm                | Customer service, IVR, narration                |
| Mathieu   | `flux-mathieu-fr`   | French   | Male   | —           | —                                | —                                               |
| Pierre    | `flux-pierre-fr`    | Canadian | Male   | Adult       | Clear, warm, professional        | Customer service, narration, financial services |
| Thierry   | `flux-thierry-fr`   | French   | Male   | Adult       | Professional, clear, comfortable | IVR, customer service, narration                |
| Veronique | `flux-veronique-fr` | Canadian | Female | Adult       | Clear, polite, friendly          | Customer service, IVR, narration                |
| Yasmine   | `flux-yasmine-fr`   | Algerian | Female | Young Adult | Clear, warm, professional        | Customer service, narration, IVR                |

## German

| Voice     | Model               | Accent   | Gender | Age   | Character                         | Use cases                        |
| --------- | ------------------- | -------- | ------ | ----- | --------------------------------- | -------------------------------- |
| Benjamin  | `flux-benjamin-de`  | German   | Male   | Adult | Professional, calm, clear         | Customer service, narration, IVR |
| Christian | `flux-christian-de` | Austrian | Male   | Adult | Clear, approachable, professional | Customer service, IVR, narration |
| Janine    | `flux-janine-de`    | German   | Female | Adult | Clear, warm, energetic            | Customer service, narration, IVR |
| Magdalena | `flux-magdalena-de` | Austrian | Female | Adult | Clear, professional, warm         | Customer service, IVR, narration |
| Moritz    | `flux-moritz-de`    | German   | Male   | Adult | Clear, professional, calm         | Customer service, IVR, narration |
| Nadine    | `flux-nadine-de`    | German   | Female | Adult | Clear, professional, polite       | Customer service, IVR, narration |
| Rolf      | `flux-rolf-de`      | German   | Male   | Adult | Raspy, confident, deep            | IVR, customer service, narration |
| Sonja     | `flux-sonja-de`     | German   | Female | Adult | Clear, professional, calm         | Customer service, IVR, narration |
| Sven      | `flux-sven-de`      | German   | Male   | Adult | Clear, knowledgeable, calm        | Customer service, IVR, narration |
| Tobias    | `flux-tobias-de`    | German   | Male   | Adult | Calm, clear, professional         | IVR, customer service, narration |
| Verena    | `flux-verena-de`    | German   | Female | Adult | Clear, professional, warm         | Customer service, IVR, narration |

## German (Swiss)

| Voice   | Model             | Accent | Gender | Age         | Character                  | Use cases                        |
| ------- | ----------------- | ------ | ------ | ----------- | -------------------------- | -------------------------------- |
| Leonie  | `flux-leonie-de`  | Swiss  | Female | Young Adult | Clear, warm, polite        | Customer service, IVR, narration |
| Yannick | `flux-yannick-de` | Swiss  | Male   | Adult       | Knowledgeable, warm, clear | Customer service, IVR, narration |

## Hindi

| Voice   | Model             | Accent | Gender | Age         | Character                   | Use cases                                       |
| ------- | ----------------- | ------ | ------ | ----------- | --------------------------- | ----------------------------------------------- |
| Ajay    | `flux-ajay-hi`    | Indian | Male   | Adult       | Clear, calm, smooth         | Customer service, narration, IVR                |
| Anjali  | `flux-anjali-hi`  | Indian | Female | Young Adult | Clear, warm, comfortable    | Customer service, IVR, financial services       |
| Arjun   | `flux-arjun-hi`   | Indian | Male   | Adult       | Patient, clear, polite      | Customer service, narration, financial services |
| Divya   | `flux-divya-hi`   | Indian | Female | Young Adult | Clear, polite, warm         | Customer service, narration, IVR                |
| Jyoti   | `flux-jyoti-hi`   | Indian | Female | Young Adult | Clear, polite, natural      | Customer service, narration, IVR                |
| Nikhil  | `flux-nikhil-hi`  | Indian | Male   | Adult       | Calm, clear, professional   | Customer service, IVR, narration                |
| Pallavi | `flux-pallavi-hi` | Indian | Female | Young Adult | Clear, expressive, polite   | Customer service, narration, IVR                |
| Prachi  | `flux-prachi-hi`  | Indian | Female | Young Adult | Cheerful, polite, clear     | Customer service, financial services, narration |
| Rahul   | `flux-rahul-hi`   | Indian | Male   | Young Adult | Clear, calm, engaging       | Customer service, narration, IVR                |
| Rajesh  | `flux-rajesh-hi`  | Indian | Male   | Adult       | Sincere, calm, deep         | Customer service, IVR, narration                |
| Ritu    | `flux-ritu-hi`    | Indian | Female | Young Adult | Polite, melodic, expressive | Customer service, narration, IVR                |
| Shreya  | `flux-shreya-hi`  | Indian | Female | Young Adult | Clear, polite, expressive   | Customer service, IVR, narration                |
| Sunita  | `flux-sunita-hi`  | Indian | Female | Young Adult | Clear, engaging, warm       | Customer service, IVR, narration                |
| Vikram  | `flux-vikram-hi`  | Indian | Male   | Adult       | Clear, calm, smooth         | Customer service, IVR, narration                |

## Italian

| Voice    | Model              | Accent  | Gender | Age         | Character                   | Use cases                        |
| -------- | ------------------ | ------- | ------ | ----------- | --------------------------- | -------------------------------- |
| Angela   | `flux-angela-it`   | Italian | Female | Young Adult | Clear, professional, polite | Customer service, narration, IVR |
| Chiara   | `flux-chiara-it`   | Italian | Female | Young Adult | Clear, warm, professional   | Customer service, narration, IVR |
| Federico | `flux-federico-it` | Italian | Male   | Adult       | Clear, calm, professional   | Customer service, narration, IVR |
| Giorgio  | `flux-giorgio-it`  | Italian | Male   | Adult       | Clear, professional, calm   | Customer service, IVR, narration |
| Matteo   | `flux-matteo-it`   | Italian | Male   | Adult       | Calm, warm, clear           | IVR, customer service, narration |
| Paola    | `flux-paola-it`    | Italian | Female | Young Adult | Clear, engaging, expressive | Customer service, narration, IVR |
| Rocco    | `flux-rocco-it`    | Italian | Male   | Adult       | Smooth, clear, natural      | Customer service, narration, IVR |
| Sofia    | `flux-sofia-it`    | Italian | Female | Young Adult | Warm, clear, professional   | Customer service, narration, IVR |
| Stefano  | `flux-stefano-it`  | Italian | Male   | Adult       | Professional, clear, calm   | Customer service, IVR, narration |
| Vincenzo | `flux-vincenzo-it` | Italian | Male   | Adult       | Clear, calm, trustworthy    | Customer service, narration, IVR |
| Vito     | `flux-vito-it`     | Italian | Male   | Adult       | Clear, engaging, smooth     | Customer service, IVR, narration |

## Japanese

| Voice  | Model            | Accent   | Gender | Age         | Character               | Use cases                        |
| ------ | ---------------- | -------- | ------ | ----------- | ----------------------- | -------------------------------- |
| Ayumi  | `flux-ayumi-ja`  | Japanese | Female | Young Adult | Cheerful, polite, warm  | Customer service, narration, IVR |
| Hayato | `flux-hayato-ja` | Japanese | Male   | Young Adult | Polite, calm, clear     | Customer service, IVR, narration |
| Nozomi | `flux-nozomi-ja` | Japanese | Female | Young Adult | Cheerful, clear, polite | Customer service, IVR, narration |
| Sayaka | `flux-sayaka-ja` | Japanese | Female | Young Adult | Polite, clear, cheerful | Customer service, narration, IVR |

## Portuguese (Brazil)

| Voice   | Model             | Accent    | Gender | Age         | Character                   | Use cases                                       |
| ------- | ----------------- | --------- | ------ | ----------- | --------------------------- | ----------------------------------------------- |
| Bianca  | `flux-bianca-pt`  | Brazilian | Female | Young Adult | Clear, approachable, polite | Customer service, narration, IVR                |
| Bruno   | `flux-bruno-pt`   | Brazilian | Male   | Adult       | Clear, professional, polite | Customer service, financial services, narration |
| Claudia | `flux-claudia-pt` | Brazilian | Female | Young Adult | Clear, professional, warm   | Customer service, IVR, narration                |
| Leandro | `flux-leandro-pt` | Brazilian | Male   | Adult       | Clear, calm, warm           | Customer service, IVR, narration                |
| Marcia  | `flux-marcia-pt`  | Brazilian | Female | Adult       | Approachable, clear, polite | Customer service, IVR, narration                |
| Mariana | `flux-mariana-pt` | Brazilian | Female | Young Adult | Clear, polite, professional | Customer service, narration, IVR                |
| Marta   | `flux-marta-pt`   | Brazilian | Female | Young Adult | Clear, professional, calm   | Customer service, IVR, narration                |
| Mateus  | `flux-mateus-pt`  | Brazilian | Male   | Adult       | Enthusiastic, calm, clear   | Customer service, IVR, narration                |
| Miguel  | `flux-miguel-pt`  | Brazilian | Male   | Adult       | Clear, professional, calm   | Customer service, IVR, narration                |
| Renato  | `flux-renato-pt`  | Brazilian | Male   | Adult       | Patient, deep, clear        | Customer service, IVR, narration                |
| Roberto | `flux-roberto-pt` | Brazilian | Male   | Adult       | Calm, clear, comfortable    | Customer service, IVR, narration                |
| Rodrigo | `flux-rodrigo-pt` | Brazilian | Male   | Adult       | Clear, patient, calm        | Customer service, IVR, narration                |

## Portuguese (Portugal)

| Voice    | Model              | Accent     | Gender | Age         | Character                        | Use cases                                 |
| -------- | ------------------ | ---------- | ------ | ----------- | -------------------------------- | ----------------------------------------- |
| Artur    | `flux-artur-pt`    | Portuguese | Male   | Adult       | Clear, professional, comfortable | Customer service, narration, IVR          |
| Benedita | `flux-benedita-pt` | Portuguese | Female | Young Adult | Clear, polite, warm              | Customer service, narration, IVR          |
| Catarina | `flux-catarina-pt` | Portuguese | Female | Young Adult | Clear, professional, calm        | Customer service, IVR, narration          |
| Hugo     | `flux-hugo-pt`     | Portuguese | Male   | Adult       | Clear, calm, smooth              | Customer service, IVR, narration          |
| Pedro    | `flux-pedro-pt`    | Portuguese | Male   | Adult       | Calm, clear, professional        | Customer service, IVR, financial services |
| Ricardo  | `flux-ricardo-pt`  | Portuguese | Male   | Adult       | Clear, professional, engaging    | Customer service, IVR, narration          |

## Russian

| Voice    | Model              | Accent  | Gender | Age         | Character                      | Use cases                        |
| -------- | ------------------ | ------- | ------ | ----------- | ------------------------------ | -------------------------------- |
| Andrei   | `flux-andrei-ru`   | Russian | Male   | Adult       | Clear, knowledgeable, calm     | Customer service, IVR, narration |
| Kirill   | `flux-kirill-ru`   | Russian | Male   | Adult       | Calm, clear, professional      | Customer service, IVR, narration |
| Maxim    | `flux-maxim-ru`    | Russian | Male   | Adult       | Calm, casual, smooth           | Customer service, narration, IVR |
| Mikhail  | `flux-mikhail-ru`  | Russian | Male   | Adult       | Calm, clear, confident         | Customer service, narration, IVR |
| Natalia  | `flux-natalia-ru`  | Russian | Female | Adult       | Clear, professional, energetic | Customer service, narration, IVR |
| Nikolai  | `flux-nikolai-ru`  | Russian | Male   | Adult       | Calm, clear, energetic         | Customer service, narration, IVR |
| Olga     | `flux-olga-ru`     | Russian | Female | Adult       | Clear, warm, polite            | Customer service, IVR, narration |
| Polina   | `flux-polina-ru`   | Russian | Female | Young Adult | Clear, energetic, polite       | Customer service, IVR, narration |
| Vladimir | `flux-vladimir-ru` | Russian | Male   | Adult       | Calm, confident, trustworthy   | Customer service, IVR, narration |

## Spanish

| Voice     | Model               | Accent         | Gender | Age         | Character                       | Use cases                        |
| --------- | ------------------- | -------------- | ------ | ----------- | ------------------------------- | -------------------------------- |
| Aina      | `flux-aina-es`      | Peninsular     | Female | Young Adult | Professional, clear, energetic  | Customer service, IVR, narration |
| Alfredo   | `flux-alfredo-es`   | Latin American | Male   | Adult       | Raspy, confident, clear         | Customer service, narration, IVR |
| Carmen    | `flux-carmen-es`    | Peninsular     | Female | Adult       | Clear, engaging, polite         | Customer service, IVR, narration |
| Cecilia   | `flux-cecilia-es`   | Argentine      | Female | Young Adult | Clear, approachable, expressive | Customer service, IVR, narration |
| Duvan     | `flux-duvan-es`     | Colombian      | Male   | Adult       | Clear, engaging, casual         | Customer service, IVR, narration |
| Eduardo   | `flux-eduardo-es`   | Peninsular     | Male   | Adult       | Clear, casual, friendly         | Customer service, IVR, narration |
| Ernesto   | `flux-ernesto-es`   | Mexican        | Male   | Adult       | Confident, deep, clear          | Customer service, narration, IVR |
| Fernanda  | `flux-fernanda-es`  | Mexican        | Female | Young Adult | Polite, clear, caring           | Customer service, IVR, narration |
| Fiorella  | `flux-fiorella-es`  | Ecuadorian     | Female | Young Adult | Clear, caring, friendly         | Customer service, IVR, narration |
| Gustavo   | `flux-gustavo-es`   | Mexican        | Male   | Adult       | Clear, professional, caring     | Customer service, IVR, narration |
| Jaime     | `flux-jaime-es`     | Peninsular     | Male   | Adult       | Clear, professional, expressive | Customer service, IVR, narration |
| Martin    | `flux-martin-es`    | Argentine      | Male   | Adult       | Enthusiastic, raspy, clear      | Customer service, narration, IVR |
| Mauricio  | `flux-mauricio-es`  | Mexican        | Male   | Adult       | Deep, clear, professional       | Customer service, narration, IVR |
| Patricia  | `flux-patricia-es`  | Mexican        | Female | Adult       | Clear, professional, warm       | Customer service, narration, IVR |
| Pilar     | `flux-pilar-es`     | Peninsular     | Female | Adult       | Clear, confident, professional  | Customer service, IVR, narration |
| Rafael    | `flux-rafael-es`    | Peninsular     | Male   | Adult       | Clear, professional, polite     | Customer service, IVR, narration |
| Tomas     | `flux-tomas-es`     | Colombian      | Male   | Adult       | Clear, patient, smooth          | Customer service, IVR, narration |
| Valentina | `flux-valentina-es` | Colombian      | Female | Young Adult | Clear, expressive, polite       | Customer service, narration, IVR |
| Ysabel    | `flux-ysabel-es`    | Venezuelan     | Female | Adult       | Clear, expressive, professional | Customer service, IVR, narration |

## Bengali — Early Access

| Voice   | Model             | Accent      | Gender | Age         | Character                     | Use cases                        |
| ------- | ----------------- | ----------- | ------ | ----------- | ----------------------------- | -------------------------------- |
| Afsana  | `flux-afsana-bn`  | Bangladeshi | Female | Young Adult | Clear, melodic, expressive    | Customer service, IVR, narration |
| Ishrat  | `flux-ishrat-bn`  | Bangladeshi | Female | Young Adult | Clear, polite, warm           | Customer service, narration, IVR |
| Mamun   | `flux-mamun-bn`   | Bangladeshi | Male   | Adult       | Clear, melodic, knowledgeable | Customer service, IVR, narration |
| Sabbir  | `flux-sabbir-bn`  | Bangladeshi | Male   | Adult       | Clear, caring, professional   | Customer service, narration, IVR |
| Shuvo   | `flux-shuvo-bn`   | Bangladeshi | Male   | Adult       | Clear, polite, engaging       | Customer service, narration, IVR |
| Sumaiya | `flux-sumaiya-bn` | Bangladeshi | Female | Young Adult | Warm, friendly, clear         | Customer service, IVR, narration |

## Bulgarian — Early Access

| Voice     | Model               | Accent    | Gender | Age         | Character                     | Use cases                        |
| --------- | ------------------- | --------- | ------ | ----------- | ----------------------------- | -------------------------------- |
| Desislava | `flux-desislava-bg` | Bulgarian | Female | Adult       | Clear, professional, engaging | Customer service, IVR, narration |
| Gergana   | `flux-gergana-bg`   | Bulgarian | Female | Young Adult | Clear, polite, warm           | Customer service, IVR, narration |

## Catalan — Early Access

| Voice | Model           | Accent  | Gender | Age         | Character           | Use cases                        |
| ----- | --------------- | ------- | ------ | ----------- | ------------------- | -------------------------------- |
| Jordi | `flux-jordi-ca` | Catalan | Male   | Adult       | Clear, warm, calm   | Customer service, narration, IVR |
| Judit | `flux-judit-ca` | Catalan | Female | Young Adult | Clear, warm, caring | Customer service, IVR, narration |

## Chinese (Mandarin) — Early Access

| Voice   | Model             | Accent           | Gender | Age         | Character                      | Use cases                        |
| ------- | ----------------- | ---------------- | ------ | ----------- | ------------------------------ | -------------------------------- |
| Bo      | `flux-bo-zh`      | Mainland Chinese | Male   | Adult       | Calm, warm, casual             | Customer service, IVR, narration |
| Haoran  | `flux-haoran-zh`  | Mainland Chinese | Male   | Young Adult | Clear, calm, professional      | Customer service, narration, IVR |
| Jian    | `flux-jian-zh`    | Mainland Chinese | Male   | Adult       | Clear, professional, confident | Customer service, narration, IVR |
| Jie     | `flux-jie-zh`     | Mainland Chinese | Male   | Adult       | Clear, polite, warm            | Customer service, narration, IVR |
| Lijuan  | `flux-lijuan-zh`  | Mainland Chinese | Female | Young Adult | Clear, melodic, professional   | Customer service, IVR, narration |
| Shufen  | `flux-shufen-zh`  | Mainland Chinese | Female | Young Adult | Polite, clear, calm            | Customer service, IVR, narration |
| Wenbo   | `flux-wenbo-zh`   | Mainland Chinese | Male   | Young Adult | Patient, calm, knowledgeable   | Customer service, narration, IVR |
| Wenjing | `flux-wenjing-zh` | Mainland Chinese | Female | Young Adult | Breathy, warm, professional    | Customer service, narration, IVR |
| Zhen    | `flux-zhen-zh`    | Mainland Chinese | Female | Young Adult | Clear, polite, professional    | Customer service, IVR, narration |

## Chinese (Taiwanese Mandarin) — Early Access

| Voice    | Model              | Accent    | Gender | Age         | Character                 | Use cases                        |
| -------- | ------------------ | --------- | ------ | ----------- | ------------------------- | -------------------------------- |
| Chiaying | `flux-chiaying-zh` | Taiwanese | Female | Young Adult | Clear, polite, warm       | Customer service, narration, IVR |
| Kuanyu   | `flux-kuanyu-zh`   | Taiwanese | Male   | Young Adult | Clear, polite, calm       | Customer service, narration, IVR |
| Yawen    | `flux-yawen-zh`    | Taiwanese | Female | Young Adult | Clear, polite, warm       | Customer service, narration, IVR |
| Yuting   | `flux-yuting-zh`   | Taiwanese | Female | Young Adult | Clear, calm, professional | Customer service, IVR, narration |

## Chinese (Cantonese) — Early Access

| Voice  | Model            | Accent    | Gender | Age         | Character           | Use cases                        |
| ------ | ---------------- | --------- | ------ | ----------- | ------------------- | -------------------------------- |
| Manlok | `flux-manlok-zh` | Hong Kong | Male   | Young Adult | Clear, warm, caring | Customer service, IVR, narration |

## Croatian — Early Access

| Voice    | Model              | Accent   | Gender | Age   | Character                 | Use cases                        |
| -------- | ------------------ | -------- | ------ | ----- | ------------------------- | -------------------------------- |
| Dalibor  | `flux-dalibor-hr`  | Croatian | Male   | Adult | Calm, clear, deep         | Customer service, IVR, narration |
| Danijela | `flux-danijela-hr` | Croatian | Female | Adult | Clear, approachable, calm | Customer service, narration, IVR |
| Domagoj  | `flux-domagoj-hr`  | Croatian | Male   | Adult | Calm, clear, engaging     | Customer service, IVR, narration |
| Jasna    | `flux-jasna-hr`    | Croatian | Female | Adult | Clear, calm, professional | Customer service, IVR, narration |
| Josipa   | `flux-josipa-hr`   | Croatian | Female | Adult | Clear, calm, professional | Customer service, IVR, narration |
| Mihaela  | `flux-mihaela-hr`  | Croatian | Female | Adult | Clear, calm, warm         | Customer service, narration, IVR |
| Vedran   | `flux-vedran-hr`   | Croatian | Male   | Adult | Calm, clear, comfortable  | Customer service, IVR, narration |

## Czech — Early Access

| Voice | Model           | Accent | Gender | Age   | Character              | Use cases                        |
| ----- | --------------- | ------ | ------ | ----- | ---------------------- | -------------------------------- |
| Jakub | `flux-jakub-cs` | Czech  | Male   | Adult | Confident, clear, warm | IVR, customer service, narration |

## Danish — Early Access

| Voice    | Model              | Accent | Gender | Age   | Character                      | Use cases                        |
| -------- | ------------------ | ------ | ------ | ----- | ------------------------------ | -------------------------------- |
| Pernille | `flux-pernille-da` | Danish | Female | Adult | Clear, professional, warm      | IVR, customer service, narration |
| Rasmus   | `flux-rasmus-da`   | Danish | Male   | Adult | Calm, clear, professional      | Customer service, IVR, narration |
| Rikke    | `flux-rikke-da`    | Danish | Female | Adult | Clear, professional, energetic | Customer service, IVR, narration |

## Estonian — Early Access

| Voice | Model           | Accent   | Gender | Age         | Character                 | Use cases                        |
| ----- | --------------- | -------- | ------ | ----------- | ------------------------- | -------------------------------- |
| Triin | `flux-triin-et` | Estonian | Female | Young Adult | Clear, professional, calm | Customer service, narration, IVR |

## Finnish — Early Access

| Voice | Model           | Accent  | Gender | Age   | Character                 | Use cases                        |
| ----- | --------------- | ------- | ------ | ----- | ------------------------- | -------------------------------- |
| Kirsi | `flux-kirsi-fi` | Finnish | Female | Adult | Clear, professional, calm | Customer service, IVR, narration |
| Teemu | `flux-teemu-fi` | Finnish | Male   | Adult | Calm, clear, professional | Customer service, IVR, narration |

## Greek — Early Access

| Voice  | Model            | Accent | Gender | Age   | Character                 | Use cases                        |
| ------ | ---------------- | ------ | ------ | ----- | ------------------------- | -------------------------------- |
| Kostas | `flux-kostas-el` | Greek  | Male   | Adult | Clear, professional, calm | IVR, customer service, narration |

## Gujarati — Early Access

| Voice   | Model             | Accent | Gender | Age         | Character                         | Use cases                        |
| ------- | ----------------- | ------ | ------ | ----------- | --------------------------------- | -------------------------------- |
| Bhavna  | `flux-bhavna-gu`  | Indian | Female | Adult       | Enthusiastic, clear, professional | Customer service, IVR, narration |
| Hetal   | `flux-hetal-gu`   | Indian | Female | Young Adult | Clear, polite, warm               | Customer service, narration, IVR |
| Jignesh | `flux-jignesh-gu` | Indian | Male   | Adult       | Clear, calm, expressive           | Customer service, IVR, narration |

## Hungarian — Early Access

| Voice  | Model            | Accent    | Gender | Age   | Character                 | Use cases                                 |
| ------ | ---------------- | --------- | ------ | ----- | ------------------------- | ----------------------------------------- |
| Bence  | `flux-bence-hu`  | Hungarian | Male   | Adult | Calm, clear, professional | Customer service, IVR, financial services |
| Eszter | `flux-eszter-hu` | Hungarian | Female | Adult | Clear, professional, calm | Customer service, IVR, narration          |
| Kinga  | `flux-kinga-hu`  | Hungarian | Female | Adult | Clear, warm, professional | Customer service, narration, IVR          |
| Tibor  | `flux-tibor-hu`  | Hungarian | Male   | Adult | Clear, calm, professional | Customer service, IVR, narration          |

## Indonesian — Early Access

| Voice | Model           | Accent     | Gender | Age         | Character                   | Use cases                        |
| ----- | --------------- | ---------- | ------ | ----------- | --------------------------- | -------------------------------- |
| Dewi  | `flux-dewi-id`  | Indonesian | Female | Young Adult | Clear, polite, energetic    | Customer service, narration, IVR |
| Fajar | `flux-fajar-id` | Indonesian | Male   | Adult       | Clear, calm, patient        | Customer service, narration, IVR |
| Fitri | `flux-fitri-id` | Indonesian | Female | Young Adult | Smooth, approachable, clear | Customer service, narration, IVR |
| Rizky | `flux-rizky-id` | Indonesian | Male   | Adult       | Clear, calm, engaging       | Customer service, narration, IVR |
| Teguh | `flux-teguh-id` | Indonesian | Male   | Adult       | Deep, clear, calm           | Customer service, IVR, narration |

## Kannada — Early Access

| Voice     | Model               | Accent | Gender | Age   | Character                 | Use cases                        |
| --------- | ------------------- | ------ | ------ | ----- | ------------------------- | -------------------------------- |
| Manjunath | `flux-manjunath-kn` | Indian | Male   | Adult | Clear, calm, professional | Customer service, IVR, narration |

## Korean — Early Access

| Voice   | Model             | Accent | Gender | Age         | Character                   | Use cases                                       |
| ------- | ----------------- | ------ | ------ | ----------- | --------------------------- | ----------------------------------------------- |
| Eunji   | `flux-eunji-ko`   | Korean | Female | Young Adult | Clear, cheerful, polite     | Customer service, narration, IVR                |
| Hyunwoo | `flux-hyunwoo-ko` | Korean | Male   | Young Adult | Polite, calm, deep          | Customer service, financial services, narration |
| Mikyung | `flux-mikyung-ko` | Korean | Female | Young Adult | Polite, clear, professional | Customer service, narration, IVR                |
| Minjun  | `flux-minjun-ko`  | Korean | Male   | Young Adult | Smooth, calm, clear         | Customer service, narration, IVR                |
| Soojin  | `flux-soojin-ko`  | Korean | Female | Young Adult | Warm, cheerful, polite      | Customer service, narration, IVR                |
| Sungmin | `flux-sungmin-ko` | Korean | Male   | Young Adult | Deep, calm, clear           | Customer service, IVR, narration                |

## Latvian — Early Access

| Voice  | Model            | Accent  | Gender | Age         | Character                 | Use cases                        |
| ------ | ---------------- | ------- | ------ | ----------- | ------------------------- | -------------------------------- |
| Agnese | `flux-agnese-lv` | Latvian | Female | Young Adult | Cheerful, clear, calm     | Customer service, narration, IVR |
| Edgars | `flux-edgars-lv` | Latvian | Male   | Adult       | Clear, calm, professional | Customer service, IVR, narration |

## Lithuanian — Early Access

| Voice   | Model             | Accent     | Gender | Age         | Character                 | Use cases                        |
| ------- | ----------------- | ---------- | ------ | ----------- | ------------------------- | -------------------------------- |
| Goda    | `flux-goda-lt`    | Lithuanian | Female | Young Adult | Clear, calm, professional | Customer service, narration, IVR |
| Neringa | `flux-neringa-lt` | Lithuanian | Female | Young Adult | Clear, calm, professional | Customer service, narration, IVR |

## Malay — Early Access

| Voice | Model           | Accent    | Gender | Age         | Character                 | Use cases                        |
| ----- | --------------- | --------- | ------ | ----------- | ------------------------- | -------------------------------- |
| Haziq | `flux-haziq-ms` | Malaysian | Male   | Young Adult | Calm, clear, warm         | Customer service, narration, IVR |
| Izzah | `flux-izzah-ms` | Malaysian | Female | Young Adult | Clear, cheerful, engaging | Customer service, IVR, narration |

## Marathi — Early Access

| Voice  | Model            | Accent | Gender | Age         | Character                 | Use cases                                       |
| ------ | ---------------- | ------ | ------ | ----------- | ------------------------- | ----------------------------------------------- |
| Pooja  | `flux-pooja-mr`  | Indian | Female | Young Adult | Clear, professional, calm | Customer service, IVR, narration                |
| Pratik | `flux-pratik-mr` | Indian | Male   | Adult       | Calm, clear, comfortable  | Customer service, narration, financial services |
| Sneha  | `flux-sneha-mr`  | Indian | Female | Young Adult | Clear, patient, warm      | Customer service, narration, IVR                |

## Norwegian — Early Access

| Voice  | Model            | Accent    | Gender | Age         | Character                 | Use cases                        |
| ------ | ---------------- | --------- | ------ | ----------- | ------------------------- | -------------------------------- |
| Erlend | `flux-erlend-no` | Norwegian | Male   | Adult       | Calm, clear, professional | Customer service, IVR, narration |
| Espen  | `flux-espen-no`  | Norwegian | Male   | Adult       | Calm, clear, professional | Customer service, IVR, narration |
| Ida    | `flux-ida-no`    | Norwegian | Female | Young Adult | Clear, warm, calm         | Customer service, narration, IVR |
| Signe  | `flux-signe-no`  | Norwegian | Female | Young Adult | Clear, calm, polite       | Customer service, IVR, narration |
| Silje  | `flux-silje-no`  | Norwegian | Female | Young Adult | Calm, clear, warm         | Customer service, IVR, narration |
| Vegard | `flux-vegard-no` | Norwegian | Male   | Adult       | Calm, clear, professional | Customer service, IVR, narration |

## Polish — Early Access

| Voice   | Model             | Accent | Gender | Age         | Character                 | Use cases                                       |
| ------- | ----------------- | ------ | ------ | ----------- | ------------------------- | ----------------------------------------------- |
| Bartosz | `flux-bartosz-pl` | Polish | Male   | Adult       | Deep, calm, clear         | Customer service, narration, financial services |
| Ewa     | `flux-ewa-pl`     | Polish | Female | Adult       | Clear, cheerful, natural  | Customer service, narration, IVR                |
| Justyna | `flux-justyna-pl` | Polish | Female | Young Adult | Clear, calm, professional | Customer service, narration, IVR                |
| Kacper  | `flux-kacper-pl`  | Polish | Male   | Adult       | Deep, calm, clear         | Customer service, narration, financial services |
| Konrad  | `flux-konrad-pl`  | Polish | Male   | Adult       | Calm, clear, professional | Customer service, narration, IVR                |
| Zuzanna | `flux-zuzanna-pl` | Polish | Female | Young Adult | Clear, enthusiastic, calm | Customer service, narration, IVR                |

## Romanian — Early Access

| Voice  | Model            | Accent   | Gender | Age   | Character                    | Use cases                        |
| ------ | ---------------- | -------- | ------ | ----- | ---------------------------- | -------------------------------- |
| Cosmin | `flux-cosmin-ro` | Romanian | Male   | Adult | Clear, calm, confident       | Customer service, IVR, narration |
| Ioana  | `flux-ioana-ro`  | Romanian | Female | Adult | Clear, melodic, professional | Customer service, IVR, narration |

## Slovak — Early Access

| Voice    | Model              | Accent | Gender | Age         | Character                 | Use cases                        |
| -------- | ------------------ | ------ | ------ | ----------- | ------------------------- | -------------------------------- |
| Dominika | `flux-dominika-sk` | Slovak | Female | Young Adult | Clear, professional, warm | Customer service, IVR, narration |
| Juraj    | `flux-juraj-sk`    | Slovak | Male   | Adult       | Sincere, clear, calm      | Customer service, IVR, narration |

## Slovenian — Early Access

| Voice  | Model            | Accent    | Gender | Age   | Character              | Use cases                                 |
| ------ | ---------------- | --------- | ------ | ----- | ---------------------- | ----------------------------------------- |
| Gregor | `flux-gregor-sl` | Slovenian | Male   | Adult | Calm, clear, confident | Customer service, IVR, financial services |
| Katja  | `flux-katja-sl`  | Slovenian | Female | Adult | Clear, smooth, warm    | Customer service, narration, IVR          |

## Swedish — Early Access

| Voice     | Model               | Accent  | Gender | Age   | Character                       | Use cases                        |
| --------- | ------------------- | ------- | ------ | ----- | ------------------------------- | -------------------------------- |
| Axel      | `flux-axel-sv`      | Swedish | Male   | Adult | Calm, clear, melodic            | Customer service, IVR, narration |
| Charlotta | `flux-charlotta-sv` | Swedish | Female | Adult | Clear, caring, warm             | Customer service, IVR, narration |
| Frida     | `flux-frida-sv`     | Swedish | Female | Adult | Clear, friendly, calm           | Customer service, IVR, narration |
| Ludvig    | `flux-ludvig-sv`    | Swedish | Male   | Adult | Knowledgeable, clear, calm      | Customer service, IVR, narration |
| Oskar     | `flux-oskar-sv`     | Swedish | Male   | Adult | Clear, energetic, calm          | Customer service, narration, IVR |
| Pontus    | `flux-pontus-sv`    | Swedish | Male   | Adult | Calm, clear, professional       | Customer service, IVR, narration |
| Wilma     | `flux-wilma-sv`     | Swedish | Female | Adult | Clear, energetic, knowledgeable | Customer service, IVR, narration |

## Tagalog — Early Access

| Voice  | Model            | Accent   | Gender | Age         | Character                   | Use cases                        |
| ------ | ---------------- | -------- | ------ | ----------- | --------------------------- | -------------------------------- |
| Jerome | `flux-jerome-tl` | Filipino | Male   | Adult       | Clear, casual, friendly     | Customer service, narration, IVR |
| Jomar  | `flux-jomar-tl`  | Filipino | Male   | Adult       | Clear, confident, energetic | Customer service, narration, IVR |
| Liezel | `flux-liezel-tl` | Filipino | Female | Young Adult | Clear, energetic, polite    | Customer service, IVR, narration |
| Noel   | `flux-noel-tl`   | Filipino | Male   | Adult       | Clear, calm, expressive     | Customer service, IVR, narration |
| Trisha | `flux-trisha-tl` | Filipino | Female | Young Adult | Clear, knowledgeable, warm  | Customer service, narration, IVR |

## Tamil — Early Access

| Voice  | Model            | Accent     | Gender | Age         | Character                     | Use cases                        |
| ------ | ---------------- | ---------- | ------ | ----------- | ----------------------------- | -------------------------------- |
| Gokul  | `flux-gokul-ta`  | Indian     | Male   | Adult       | Patient, clear, knowledgeable | Customer service, narration, IVR |
| Kavya  | `flux-kavya-ta`  | Indian     | Female | Young Adult | Clear, knowledgeable, polite  | Customer service, narration, IVR |
| Sowmya | `flux-sowmya-ta` | Sri Lankan | Female | Adult       | Clear, professional, warm     | Customer service, IVR, narration |
| Vinoth | `flux-vinoth-ta` | Indian     | Male   | Adult       | Clear, patient, calm          | Customer service, narration, IVR |

## Telugu — Early Access

| Voice   | Model             | Accent | Gender | Age         | Character                     | Use cases                        |
| ------- | ----------------- | ------ | ------ | ----------- | ----------------------------- | -------------------------------- |
| Pavan   | `flux-pavan-te`   | Indian | Male   | Adult       | Clear, patient, professional  | Customer service, IVR, narration |
| Ravi    | `flux-ravi-te`    | Indian | Male   | Adult       | Clear, engaging, professional | Customer service, IVR, narration |
| Sravani | `flux-sravani-te` | Indian | Female | Young Adult | Clear, polite, knowledgeable  | Customer service, narration, IVR |

## Turkish — Early Access

| Voice  | Model            | Accent  | Gender | Age         | Character                      | Use cases                        |
| ------ | ---------------- | ------- | ------ | ----------- | ------------------------------ | -------------------------------- |
| Dilek  | `flux-dilek-tr`  | Turkish | Female | Young Adult | Clear, professional, warm      | Customer service, narration, IVR |
| Ecem   | `flux-ecem-tr`   | Turkish | Female | Young Adult | Clear, melodic, professional   | Customer service, IVR, narration |
| Emre   | `flux-emre-tr`   | Turkish | Male   | Adult       | Clear, knowledgeable, calm     | Customer service, IVR, narration |
| Gizem  | `flux-gizem-tr`  | Turkish | Female | Young Adult | Clear, professional, polite    | Customer service, narration, IVR |
| Mehmet | `flux-mehmet-tr` | Turkish | Male   | Adult       | Deep, clear, calm              | Customer service, narration, IVR |
| Serkan | `flux-serkan-tr` | Turkish | Male   | Adult       | Clear, professional, confident | Customer service, IVR, narration |
| Zeynep | `flux-zeynep-tr` | Turkish | Female | Young Adult | Clear, warm, polite            | Customer service, IVR, narration |

## Ukrainian — Early Access

| Voice    | Model              | Accent    | Gender | Age         | Character             | Use cases                        |
| -------- | ------------------ | --------- | ------ | ----------- | --------------------- | -------------------------------- |
| Denys    | `flux-denys-uk`    | Ukrainian | Male   | Adult       | Calm, clear, engaging | Customer service, IVR, narration |
| Solomiya | `flux-solomiya-uk` | Ukrainian | Female | Young Adult | Clear, polite, warm   | Customer service, IVR, narration |

## Urdu — Early Access

| Voice   | Model             | Accent    | Gender | Age   | Character               | Use cases                        |
| ------- | ----------------- | --------- | ------ | ----- | ----------------------- | -------------------------------- |
| Ambreen | `flux-ambreen-ur` | Pakistani | Female | Adult | Clear, polite, friendly | Customer service, IVR, narration |
| Usman   | `flux-usman-ur`   | Pakistani | Male   | Adult | Clear, calm, caring     | IVR, narration, customer service |

## Vietnamese — Early Access

| Voice | Model          | Accent              | Gender | Age   | Character                    | Use cases                        |
| ----- | -------------- | ------------------- | ------ | ----- | ---------------------------- | -------------------------------- |
| Hoa   | `flux-hoa-vi`  | Southern Vietnamese | Female | Adult | Professional, clear, melodic | Customer service, IVR, narration |
| Minh  | `flux-minh-vi` | Northern Vietnamese | Male   | Adult | Clear, calm, professional    | Customer service, narration, IVR |

## Languages

Flux TTS voices speak English and 41 other languages. English voices cover American, British, Irish, Australian, Canadian, South African, Indian, Singaporean, and Filipino English, plus English spoken with accents from 38 other languages (see [More voices](#more-voices)). The 41 other languages are:

Bengali (`bn`), Bulgarian (`bg`), Catalan (`ca`), Chinese (`zh`), Croatian (`hr`), Czech (`cs`), Danish (`da`), Dutch (`nl`), Estonian (`et`), Finnish (`fi`), French (`fr`), German (`de`), Greek (`el`), Gujarati (`gu`), Hindi (`hi`), Hungarian (`hu`), Indonesian (`id`), Italian (`it`), Japanese (`ja`), Kannada (`kn`), Korean (`ko`), Latvian (`lv`), Lithuanian (`lt`), Malay (`ms`), Marathi (`mr`), Norwegian (`no`), Polish (`pl`), Portuguese (`pt`), Romanian (`ro`), Russian (`ru`), Slovak (`sk`), Slovenian (`sl`), Spanish (`es`), Swedish (`sv`), Tagalog (`tl`), Tamil (`ta`), Telugu (`te`), Turkish (`tr`), Ukrainian (`uk`), Urdu (`ur`), Vietnamese (`vi`).

Languages marked Early Access don't have text normalization yet: numbers, dates, and abbreviations are read as written, so write them out in words. Text normalization is available for English, German, Dutch, French, Hindi, Italian, Japanese, Portuguese, Russian, and Spanish.

The voices in these 41 languages are available on `api.deepgram.com`, `api.us.deepgram.com`, `api.eu.deepgram.com`, and `api.in.deepgram.com`; they aren't yet available on the Australia endpoint (`api.au.deepgram.com`).

## Related resources

* [Getting Started (Streaming)](/docs/flux-tts/quickstart) — connect and synthesize with a voice
* [Getting Started (Batch)](/docs/flux-tts/batch) — one-shot synthesis
* [Feature Overview](/docs/flux-tts/feature-overview)
* [Migrating from Aura to Flux TTS](/docs/flux-tts/migrating)