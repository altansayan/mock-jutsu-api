# ISO 20022 message schemas (official)

Downloaded 2026-12-11 from the ISO 20022 message catalogue:

- https://www.iso20022.org/sites/default/files/documents/messages/camt/schemas/camt.053.001.02.xsd
- https://www.iso20022.org/sites/default/files/documents/messages/pain/schemas/pain.001.001.09.xsd
- https://www.iso20022.org/sites/default/files/documents/messages/pain/schemas/pain.008.001.08.xsd

Until 2026-12 this folder held hand-written *simplified* schemas. They accepted messages the real
schema rejects (e.g. camt.053 `<Sts><Cd>BOOK</Cd></Sts>`, balances after entries), so the
"XSD valid" tests passed on invalid output. Do not replace these files with simplified copies.
