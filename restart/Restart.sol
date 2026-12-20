// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {ERC721} from "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import {MerkleProof} from "@openzeppelin/contracts/utils/cryptography/MerkleProof.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/// @notice Independent community reissue. The root must be reviewed before deployment.
contract Restart is ERC721, ReentrancyGuard {
    uint256 public constant MAX_ID = 1420;
    uint256 public constant MAX_BATCH = 40;
    string public constant BASE_URI = "ipfs://QmYRWWbTCrbWNyu37RxCmXggom3nm8HkKKC34YUdyjNLDe/";
    bytes32 public immutable snapshotRoot;
    uint256 public totalSupply;

    struct Allocation {
        uint256 tokenId;
        address recipient;
        bytes32[] proof;
    }

    error EmptySnapshot();
    error BadBatchSize();
    error InvalidAllocation(uint256 tokenId);

    constructor(bytes32 root) ERC721("Corrupted Punks Community Restart", "CPR") {
        if (root == bytes32(0)) revert EmptySnapshot();
        snapshotRoot = root;
    }

    function _baseURI() internal pure override returns (string memory) {
        return BASE_URI;
    }

    function issued(uint256 id) public view returns (bool) {
        return _ownerOf(id) != address(0);
    }

    /// @notice Anyone can sponsor gas. Only committed recipients can receive initial mints.
    /// Valid repeats are skipped, even if the original recipient has since transferred.
    function distribute(Allocation[] calldata batch) external nonReentrant {
        if (batch.length == 0 || batch.length > MAX_BATCH) revert BadBatchSize();
        for (uint256 i; i < batch.length; ++i) {
            Allocation calldata a = batch[i];
            uint256 id = a.tokenId;
            bytes32 leaf = keccak256(bytes.concat(keccak256(abi.encode(id, a.recipient))));
            if (id == 0 || id > MAX_ID || a.recipient == address(0) ||
                !MerkleProof.verifyCalldata(a.proof, snapshotRoot, leaf)) {
                revert InvalidAllocation(id);
            }
            if (issued(id)) continue;
            ++totalSupply;
            _safeMint(a.recipient, id);
        }
    }
}
