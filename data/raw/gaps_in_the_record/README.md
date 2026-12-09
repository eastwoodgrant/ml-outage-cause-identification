# Gaps in the Record

This repository contains the code and primary dataset for the Internet Intelligence Research Lab's FOCI '26 paper, _Gaps in the Record: On the Observability and Documentation of Internet Shutdowns_ by authors Simon Cheek, Zachary S. Bischof, Amanda Meng, and Alberto Dainotti.

Much of the analysis used in this paper extends the work of the Internet Intelligence Research Lab's Sigcomm '23 paper, _Destination Unreachable: Characterizing Internet Outages and Shutdowns_ by authors Zachary S. Bischof, Kennedy Pitcher, Esteban Carisimo, Amanda Meng, Rafael Bezerra Nunes, Ramakrishna Padmanabhan, Molly Roberts, Alex C. Snoeren, and Alberto Dainotti. The [full paper is publicly available](https://dl.acm.org/doi/10.1145/3603269.3604883) on the ACM Digital Library.

## Data

This repository assumes data from two main sources, IODA and KIO (AccessNow). KIO's raw data is included, but IODA's is not as it is not currently publicly available. The final dataset mentioned in the paper containing 73 KIO events undocumented by IODA is located at `../Data/GapsInTheRecordDataset.csv`.
