# CreatorCoinTierBuyback

Base smart contract for Pinex SaaS tier payments.

Customers call `payTier()` with ETH on Base. The contract emits `TierPaid`, which the FastAPI backend verifies before activating the tenant plan.

ETH collected by the contract can be used for PAPPARDELLE buybacks through `executeBuyback()` or `payTierAndBuyback()` using calldata generated from Zora/Uniswap routing. Only owner-approved swap targets are allowed, and the contract requires the PAPPARDELLE token balance to increase before forwarding tokens to the treasury. There is no ETH withdrawal function.

Constructor arguments:

```text
initialOwner
tokenAddress = 0x41859a1048fb4f8d668861b1249504bf52e6d3bd
initialTreasury
starterPriceWei
proPriceWei
deskPriceWei
```

Default tier IDs expected by the backend:

```text
1 = starter
2 = pro
3 = desk
```

After deployment, set:

```text
BASE_BUYBACK_CONTRACT_ADDRESS=0x3574a02F00527CD782FAF6Cb37F8ce28bC56e591
BASE_BUYBACK_TOKEN_ADDRESS=0x41859a1048fb4f8d668861b1249504bf52e6d3bd
BASE_BUYBACK_TREASURY_ADDRESS=0x...
```
