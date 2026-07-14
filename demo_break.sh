#!/bin/sh
# Corrupt the supplier file: duplicate id + bad rating + bad iata flag
printf "3888,150%%,Narnia,2.0,x\n35029,not-a-rating,Atlantis,1.0,t\n" >> data/01_raw/companies.csv
echo "companies.csv corrupted (2 bad rows appended)"
