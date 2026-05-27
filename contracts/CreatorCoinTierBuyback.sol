// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

interface IERC20 {
    function balanceOf(address account) external view returns (uint256);
    function transfer(address to, uint256 amount) external returns (bool);
}

contract CreatorCoinTierBuyback {
    error NotOwner();
    error Reentrant();
    error InvalidAddress();
    error TierDisabled();
    error WrongPaymentAmount();
    error SwapTargetNotAllowed();
    error BuybackFailed();
    error BuybackOutputTooLow();
    error TokenTransferFailed();

    event OwnershipTransferred(address indexed previousOwner, address indexed newOwner);
    event TierConfigured(uint8 indexed tier, uint256 priceWei, bool enabled);
    event TreasuryUpdated(address indexed treasury);
    event SwapTargetUpdated(address indexed target, bool allowed);
    event TierPaid(
        address indexed payer,
        bytes32 indexed tenantRef,
        uint8 indexed tier,
        uint256 amountWei,
        bytes32 paymentRef
    );
    event BuybackExecuted(
        address indexed target,
        uint256 ethIn,
        uint256 tokensOut,
        address indexed tokenRecipient
    );

    struct TierConfig {
        uint256 priceWei;
        bool enabled;
    }

    IERC20 public immutable buybackToken;
    address public owner;
    address public tokenTreasury;
    bool private locked;

    mapping(uint8 tier => TierConfig config) public tiers;
    mapping(address target => bool allowed) public allowedSwapTargets;

    modifier onlyOwner() {
        if (msg.sender != owner) revert NotOwner();
        _;
    }

    modifier nonReentrant() {
        if (locked) revert Reentrant();
        locked = true;
        _;
        locked = false;
    }

    constructor(
        address initialOwner,
        address tokenAddress,
        address initialTreasury,
        uint256 starterPriceWei,
        uint256 proPriceWei,
        uint256 deskPriceWei
    ) {
        if (initialOwner == address(0) || tokenAddress == address(0) || initialTreasury == address(0)) {
            revert InvalidAddress();
        }
        owner = initialOwner;
        buybackToken = IERC20(tokenAddress);
        tokenTreasury = initialTreasury;

        tiers[1] = TierConfig(starterPriceWei, true);
        tiers[2] = TierConfig(proPriceWei, true);
        tiers[3] = TierConfig(deskPriceWei, true);

        emit OwnershipTransferred(address(0), initialOwner);
        emit TreasuryUpdated(initialTreasury);
        emit TierConfigured(1, starterPriceWei, true);
        emit TierConfigured(2, proPriceWei, true);
        emit TierConfigured(3, deskPriceWei, true);
    }

    receive() external payable {}

    function transferOwnership(address newOwner) external onlyOwner {
        if (newOwner == address(0)) revert InvalidAddress();
        emit OwnershipTransferred(owner, newOwner);
        owner = newOwner;
    }

    function setTier(uint8 tier, uint256 priceWei, bool enabled) external onlyOwner {
        tiers[tier] = TierConfig(priceWei, enabled);
        emit TierConfigured(tier, priceWei, enabled);
    }

    function setTokenTreasury(address newTreasury) external onlyOwner {
        if (newTreasury == address(0)) revert InvalidAddress();
        tokenTreasury = newTreasury;
        emit TreasuryUpdated(newTreasury);
    }

    function setSwapTarget(address target, bool allowed) external onlyOwner {
        if (target == address(0)) revert InvalidAddress();
        allowedSwapTargets[target] = allowed;
        emit SwapTargetUpdated(target, allowed);
    }

    function payTier(uint8 tier, bytes32 tenantRef, bytes32 paymentRef) external payable nonReentrant {
        _collectTierPayment(tier, tenantRef, paymentRef);
    }

    function payTierAndBuyback(
        uint8 tier,
        bytes32 tenantRef,
        bytes32 paymentRef,
        address swapTarget,
        bytes calldata swapData,
        uint256 minTokensOut
    ) external payable nonReentrant {
        uint256 amountWei = _collectTierPayment(tier, tenantRef, paymentRef);
        _buyback(swapTarget, swapData, amountWei, minTokensOut);
    }

    function executeBuyback(
        address swapTarget,
        bytes calldata swapData,
        uint256 amountWei,
        uint256 minTokensOut
    ) external onlyOwner nonReentrant {
        _buyback(swapTarget, swapData, amountWei, minTokensOut);
    }

    function sweepTokens(uint256 amount) external onlyOwner nonReentrant {
        if (!buybackToken.transfer(tokenTreasury, amount)) revert TokenTransferFailed();
    }

    function _collectTierPayment(uint8 tier, bytes32 tenantRef, bytes32 paymentRef) private returns (uint256) {
        TierConfig memory config = tiers[tier];
        if (!config.enabled) revert TierDisabled();
        if (msg.value != config.priceWei) revert WrongPaymentAmount();
        emit TierPaid(msg.sender, tenantRef, tier, msg.value, paymentRef);
        return msg.value;
    }

    function _buyback(
        address swapTarget,
        bytes calldata swapData,
        uint256 amountWei,
        uint256 minTokensOut
    ) private {
        if (!allowedSwapTargets[swapTarget]) revert SwapTargetNotAllowed();
        uint256 beforeBalance = buybackToken.balanceOf(address(this));
        (bool ok,) = swapTarget.call{value: amountWei}(swapData);
        if (!ok) revert BuybackFailed();

        uint256 tokensOut = buybackToken.balanceOf(address(this)) - beforeBalance;
        if (tokensOut < minTokensOut) revert BuybackOutputTooLow();
        if (!buybackToken.transfer(tokenTreasury, tokensOut)) revert TokenTransferFailed();
        emit BuybackExecuted(swapTarget, amountWei, tokensOut, tokenTreasury);
    }
}
